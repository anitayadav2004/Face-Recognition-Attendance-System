from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc, case
from typing import List, Dict, Tuple, Optional
from datetime import datetime, date, timedelta
from collections import defaultdict
import logging
from app.models.student import Student
from app.models.class_model import Class
from app.models.attendance import Attendance, AttendanceStatus
from app.models.attendance_session import AttendanceSession
from app.schemas.dashboard import (
    DashboardStats, ClassAttendanceTrend, StudentPerformance,
    AttendanceHeatmap, MonthlyReport, LowAttendanceAlert
)

logger = logging.getLogger(__name__)

class DashboardService:
    """Service for dashboard analytics and statistics"""
    
    @staticmethod
    def get_dashboard_stats(db: Session) -> DashboardStats:
        """Get overall dashboard statistics"""
        
        today = date.today()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Total counts
        total_students = db.query(func.count(Student.id)).scalar()
        total_classes = db.query(func.count(Class.id)).scalar()
        
        # Sessions today
        sessions_today = db.query(func.count(AttendanceSession.id)).filter(
            func.date(AttendanceSession.started_at) == today
        ).scalar()
        
        # Sessions this month
        sessions_month = db.query(func.count(AttendanceSession.id)).filter(
            func.date(AttendanceSession.started_at) >= month_ago
        ).scalar()
        
        # Today's attendance
        present_today = db.query(func.count(Attendance.id)).filter(
            and_(
                func.date(Attendance.date) == today,
                Attendance.status == AttendanceStatus.PRESENT
            )
        ).scalar()
        
        absent_today = db.query(func.count(Attendance.id)).filter(
            and_(
                func.date(Attendance.date) == today,
                Attendance.status == AttendanceStatus.ABSENT
            )
        ).scalar()
        
        # Calculate averages
        avg_today = (present_today / (present_today + absent_today) * 100) if (present_today + absent_today) > 0 else 0
        
        # Week average
        week_attendance = db.query(
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.PRESENT, 1),
                    else_=0
                )
            ).label('present'),
            func.count(Attendance.id).label('total')
        ).filter(
            func.date(Attendance.date) >= week_ago
        ).first()


        
        avg_week = (week_attendance.present / week_attendance.total * 100) if week_attendance.total > 0 else 0
        
        # Month average
        month_attendance = db.query(
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.PRESENT, 1),
                    else_=0
                )
            ).label('present'),
            func.count(Attendance.id).label('total')
        ).filter(
            func.date(Attendance.date) >= month_ago
        ).first()

        
        avg_month = (month_attendance.present / month_attendance.total * 100) if month_attendance.total > 0 else 0
        
        return DashboardStats(
            total_students=total_students,
            total_classes=total_classes,
            total_sessions_today=sessions_today,
            total_sessions_this_month=sessions_month,
            average_attendance_today=round(avg_today, 2),
            average_attendance_week=round(avg_week, 2),
            average_attendance_month=round(avg_month, 2),
            students_present_today=present_today,
            students_absent_today=absent_today
        )
    
    @staticmethod
    def get_class_attendance_trend(
        db: Session,
        class_id: int,
        days: int = 30
    ) -> ClassAttendanceTrend:
        """Get attendance trend for a specific class"""
        
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        class_obj = db.query(Class).filter(Class.id == class_id).first()
        if not class_obj:
            return None
        
        # Get daily attendance data
        daily_data = db.query(
            func.date(Attendance.date).label('date'),
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.PRESENT, 1),
                    else_=0
                )
            ).label('present'),
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.ABSENT, 1),
                    else_=0
                )
            ).label('absent')
        ).filter(
            and_(
                Attendance.class_id == class_id,
                func.date(Attendance.date) >= start_date,
                func.date(Attendance.date) <= end_date
            )
        ).group_by(func.date(Attendance.date)).all()

        
        # Format data
        dates = []
        percentages = []
        present_counts = []
        absent_counts = []
        
        for record in daily_data:
            dates.append(record.date.strftime('%Y-%m-%d'))
            total = record.present + record.absent
            percentage = (record.present / total * 100) if total > 0 else 0
            percentages.append(round(percentage, 2))
            present_counts.append(record.present)
            absent_counts.append(record.absent)
        
        return ClassAttendanceTrend(
            class_id=class_id,
            class_name=class_obj.name,
            dates=dates,
            attendance_percentages=percentages,
            present_counts=present_counts,
            absent_counts=absent_counts
        )
    
    @staticmethod
    def get_student_performance(
        db: Session,
        class_id: Optional[int] = None,
        limit: int = 10
    ) -> List[StudentPerformance]:
        """Get top performing and struggling students"""
        
        # Get student attendance data
        query = db.query(
            Student.id,
            Student.name,
            Student.roll_number,
            func.count(Attendance.id).label('total'),
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.PRESENT, 1),
                    else_=0
                )
            ).label('present'),

            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.ABSENT, 1),
                    else_=0
                )
            ).label('absent'),

            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.LATE, 1),
                    else_=0
                )
            ).label('late')
        ).join(Attendance, Student.id == Attendance.student_id)
        
        if class_id:
            query = query.filter(Student.class_id == class_id)
        
        query = query.group_by(Student.id, Student.name, Student.roll_number)
        
        students = query.all()
        
        performances = []
        
        for student in students:
            total = student.total or 0
            present = student.present or 0
            percentage = (present / total * 100) if total > 0 else 0
            
            # Get last 7 days attendance
            last_7_days = DashboardService._get_last_7_days_attendance(db, student.id)
            
            # Calculate trend
            trend = DashboardService._calculate_trend(db, student.id)
            
            performances.append(StudentPerformance(
                student_id=student.id,
                name=student.name,
                roll_number=student.roll_number,
                total_sessions=total,
                present=present,
                absent=student.absent or 0,
                late=student.late or 0,
                percentage=round(percentage, 2),
                trend=trend,
                last_7_days=last_7_days
            ))
        
        # Sort by percentage
        performances.sort(key=lambda x: x.percentage, reverse=True)
        
        return performances[:limit]
    
    @staticmethod
    def _get_last_7_days_attendance(db: Session, student_id: int) -> List[bool]:
        """Get attendance status for last 7 days"""
        end_date = date.today()
        start_date = end_date - timedelta(days=7)
        
        attendance_records = db.query(Attendance).filter(
            and_(
                Attendance.student_id == student_id,
                func.date(Attendance.date) >= start_date,
                func.date(Attendance.date) <= end_date
            )
        ).order_by(Attendance.date).all()
        
        # Create map of dates to status
        attendance_map = {
            record.date.date(): record.status == AttendanceStatus.PRESENT
            for record in attendance_records
        }
        
        # Fill in last 7 days
        last_7_days = []
        for i in range(7):
            day = end_date - timedelta(days=6-i)
            last_7_days.append(attendance_map.get(day, False))
        
        return last_7_days
    
    @staticmethod
    def _calculate_trend(db: Session, student_id: int) -> str:
        """Calculate attendance trend (improving/declining/stable)"""
        # Get last 14 days attendance
        end_date = date.today()
        mid_date = end_date - timedelta(days=7)
        start_date = end_date - timedelta(days=14)
        
        # First week percentage
        first_week = db.query(Attendance).filter(
            and_(
                Attendance.student_id == student_id,
                func.date(Attendance.date) >= start_date,
                func.date(Attendance.date) < mid_date
            )
        ).all()
        
        first_week_present = sum(1 for a in first_week if a.status == AttendanceStatus.PRESENT)
        first_week_pct = (first_week_present / len(first_week) * 100) if first_week else 0
        
        # Second week percentage
        second_week = db.query(Attendance).filter(
            and_(
                Attendance.student_id == student_id,
                func.date(Attendance.date) >= mid_date,
                func.date(Attendance.date) <= end_date
            )
        ).all()
        
        second_week_present = sum(1 for a in second_week if a.status == AttendanceStatus.PRESENT)
        second_week_pct = (second_week_present / len(second_week) * 100) if second_week else 0
        
        # Determine trend
        if second_week_pct > first_week_pct + 10:
            return "improving"
        elif second_week_pct < first_week_pct - 10:
            return "declining"
        else:
            return "stable"
    
    @staticmethod
    def get_attendance_heatmap(
        db: Session,
        class_id: int,
        days: int = 30
    ) -> AttendanceHeatmap:
        """Generate attendance heatmap for visualization"""
        
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        class_obj = db.query(Class).filter(Class.id == class_id).first()
        if not class_obj:
            return None
        
        # Get all students in class
        students = db.query(Student).filter(Student.class_id == class_id).all()
        
        # Generate date range
        dates = []
        current_date = start_date
        while current_date <= end_date:
            dates.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        # Get attendance for each student
        student_data = []
        
        for student in students:
            # Get attendance records
            records = db.query(Attendance).filter(
                and_(
                    Attendance.student_id == student.id,
                    func.date(Attendance.date) >= start_date,
                    func.date(Attendance.date) <= end_date
                )
            ).all()
            
            # Create attendance map
            attendance_map = {
                record.date.date().strftime('%Y-%m-%d'): 1 if record.status == AttendanceStatus.PRESENT else 0
                for record in records
            }
            
            # Fill daily attendance array
            daily_attendance = [attendance_map.get(d, -1) for d in dates]  # -1 = no session
            
            student_data.append({
                "name": student.name,
                "roll_number": student.roll_number,
                "daily_attendance": daily_attendance
            })
        
        return AttendanceHeatmap(
            class_id=class_id,
            class_name=class_obj.name,
            dates=dates,
            students=student_data
        )
    
    @staticmethod
    def get_low_attendance_alerts(
        db: Session,
        threshold: float = 75.0,
        days: int = 30
    ) -> List[LowAttendanceAlert]:
        """Get students with low attendance for alerts"""
        
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        # Query students with attendance below threshold
        students = db.query(
            Student.id,
            Student.name,
            Student.roll_number,
            Class.name.label('class_name'),
            func.count(Attendance.id).label('total'),
            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.PRESENT, 1),
                    else_=0
                )
            ).label('present'),

            func.sum(
                case(
                    (Attendance.status == AttendanceStatus.ABSENT, 1),
                    else_=0
                )
            ).label('absent')
        ).join(Class, Student.class_id == Class.id)\
         .join(Attendance, Student.id == Attendance.student_id)\
         .filter(func.date(Attendance.date) >= start_date)\
         .group_by(Student.id, Student.name, Student.roll_number, Class.name)\
         .all()
        
        alerts = []
        
        for student in students:
            total = student.total or 0
            present = student.present or 0
            percentage = (present / total * 100) if total > 0 else 0
            
            if percentage < threshold:
                # Get last present date
                last_present = db.query(Attendance).filter(
                    and_(
                        Attendance.student_id == student.id,
                        Attendance.status == AttendanceStatus.PRESENT
                    )
                ).order_by(desc(Attendance.date)).first()
                
                alerts.append(LowAttendanceAlert(
                    student_id=student.id,
                    name=student.name,
                    roll_number=student.roll_number,
                    class_name=student.class_name,
                    attendance_percentage=round(percentage, 2),
                    absent_days=student.absent or 0,
                    last_present=last_present.date if last_present else None
                ))
        
        return alerts
    
    @staticmethod
    def generate_monthly_report(
        db: Session,
        month: int,
        year: int,
        class_id: Optional[int] = None
    ) -> MonthlyReport:
        """Generate comprehensive monthly report"""
        
        # Date range for the month
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # Total sessions
        sessions_query = db.query(func.count(AttendanceSession.id)).filter(
            and_(
                func.date(AttendanceSession.started_at) >= start_date,
                func.date(AttendanceSession.started_at) <= end_date
            )
        )
        
        if class_id:
            sessions_query = sessions_query.filter(AttendanceSession.class_id == class_id)
        
        total_sessions = sessions_query.scalar()
        
        # Total students
        students_query = db.query(func.count(Student.id))
        if class_id:
            students_query = students_query.filter(Student.class_id == class_id)
        
        total_students = students_query.scalar()
        
        # Overall attendance
        attendance_query = db.query(
            func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT).label('present'),
            func.count(Attendance.id).label('total')
        ).filter(
            and_(
                func.date(Attendance.date) >= start_date,
                func.date(Attendance.date) <= end_date
            )
        )
        
        if class_id:
            attendance_query = attendance_query.filter(Attendance.class_id == class_id)
        
        attendance_stats = attendance_query.first()
        overall_percentage = (attendance_stats.present / attendance_stats.total * 100) if attendance_stats.total > 0 else 0
        
        # Class-wise statistics (if not filtering by class)
        class_wise_stats = []
        if not class_id:
            classes = db.query(Class).all()
            for cls in classes:
                cls_attendance = db.query(
                    func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT).label('present'),
                    func.count(Attendance.id).label('total')
                ).filter(
                    and_(
                        Attendance.class_id == cls.id,
                        func.date(Attendance.date) >= start_date,
                        func.date(Attendance.date) <= end_date
                    )
                ).first()
                
                cls_percentage = (cls_attendance.present / cls_attendance.total * 100) if cls_attendance.total > 0 else 0
                
                class_wise_stats.append({
                    "class_id": cls.id,
                    "class_name": cls.name,
                    "total_sessions": cls_attendance.total,
                    "percentage": round(cls_percentage, 2)
                })
        
        # Daily averages
        daily_averages = []
        current_date = start_date
        while current_date <= end_date:
            day_attendance = db.query(
                func.count(Attendance.id).filter(Attendance.status == AttendanceStatus.PRESENT).label('present'),
                func.count(Attendance.id).label('total')
            ).filter(func.date(Attendance.date) == current_date)
            
            if class_id:
                day_attendance = day_attendance.filter(Attendance.class_id == class_id)
            
            day_stats = day_attendance.first()
            day_percentage = (day_stats.present / day_stats.total * 100) if day_stats.total > 0 else 0
            daily_averages.append(round(day_percentage, 2))
            
            current_date += timedelta(days=1)
        
        return MonthlyReport(
            month=start_date.strftime('%B'),
            year=year,
            class_id=class_id,
            total_sessions=total_sessions,
            total_students=total_students,
            overall_percentage=round(overall_percentage, 2),
            class_wise_stats=class_wise_stats,
            daily_averages=daily_averages
        )