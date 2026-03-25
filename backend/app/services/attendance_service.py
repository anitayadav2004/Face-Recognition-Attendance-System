from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from sqlalchemy.sql import case
from typing import List, Optional, Tuple, Dict
from datetime import datetime, date, timedelta
import logging
from app.models.attendance import Attendance, AttendanceStatus
from app.models.attendance_session import AttendanceSession
from app.models.student import Student
from app.models.class_model import Class
from app.schemas.attendance import (
    AttendanceSessionCreate, AttendanceMarkRequest,
    AttendanceStats, StudentAttendanceDetail
)

logger = logging.getLogger(__name__)

class AttendanceService:
    """Service for attendance operations"""
    
    @staticmethod
    def create_session(
        db: Session,
        session_data: AttendanceSessionCreate,
        user_id: int
    ) -> AttendanceSession:
        """Create a new attendance session"""
        # Check if active session already exists for this class
        active_session = db.query(AttendanceSession).filter(
            and_(
                AttendanceSession.class_id == session_data.class_id,
                AttendanceSession.is_active == True
            )
        ).first()
        
        if active_session:
            raise ValueError("An active attendance session already exists for this class")
        
        session = AttendanceSession(
            class_id=session_data.class_id,
            session_name=session_data.session_name,
            started_by=user_id,
            schedule_time=session_data.schedule_time
        )
        
        db.add(session)
        db.commit()
        db.refresh(session)
        
        logger.info(f"Created attendance session {session.id} for class {session_data.class_id}")
        return session
    
    @staticmethod
    def end_session(db: Session, session_id: int, user_id: int) -> bool:
        """End an active attendance session"""
        session = db.query(AttendanceSession).filter(
            AttendanceSession.id == session_id
        ).first()
        
        if not session:
            return False
        
        if not session.is_active:
            raise ValueError("Session is already ended")
        
        session.is_active = False
        session.ended_at = datetime.now()
        
        # Mark all students who didn't attend as absent
        AttendanceService._mark_absent_students(db, session)
        
        db.commit()
        
        logger.info(f"Ended attendance session {session_id}")
        return True
    
    @staticmethod
    def _mark_absent_students(db: Session, session: AttendanceSession):
        """Mark students who didn't attend as absent"""
        # Get all students in the class
        all_students = db.query(Student).filter(
            Student.class_id == session.class_id
        ).all()
        
        # Get students who already have attendance marked
        marked_student_ids = db.query(Attendance.student_id).filter(
            Attendance.session_id == session.id
        ).all()
        marked_ids = [sid[0] for sid in marked_student_ids]
        
        # Mark absent for students not present
        for student in all_students:
            if student.id not in marked_ids:
                absent_record = Attendance(
                    session_id=session.id,
                    student_id=student.id,
                    class_id=session.class_id,
                    status=AttendanceStatus.ABSENT,
                    is_manual=True
                )
                db.add(absent_record)
        
        db.commit()
    
    @staticmethod
    def mark_attendance(
        db: Session,
        attendance_data: AttendanceMarkRequest,
        user_id: Optional[int] = None
    ) -> Tuple[Attendance, str]:
        """
        Mark attendance for a student
        Returns (Attendance, message)
        """
        # Verify session is active
        session = db.query(AttendanceSession).filter(
            AttendanceSession.id == attendance_data.session_id
        ).first()
        
        if not session:
            raise ValueError("Session not found")
        
        if not session.is_active:
            raise ValueError("Session is not active")
        
        # Check if already marked in this session
        existing = db.query(Attendance).filter(
            and_(
                Attendance.session_id == attendance_data.session_id,
                Attendance.student_id == attendance_data.student_id
            )
        ).first()
        
        if existing:
            # Update existing record if manual override
            if attendance_data.is_manual:
                existing.status = attendance_data.status
                existing.marked_by = user_id
                existing.is_manual = True
                db.commit()
                db.refresh(existing)
                return existing, "Attendance updated (manual override)"
            else:
                return existing, "Already marked in this session"
        
        # Create new attendance record
        attendance = Attendance(
            session_id=attendance_data.session_id,
            student_id=attendance_data.student_id,
            class_id=session.class_id,
            status=attendance_data.status,
            confidence_score=attendance_data.confidence_score,
            image_url=attendance_data.image_url,
            marked_by=user_id,
            is_manual=attendance_data.is_manual
        )
        
        db.add(attendance)
        db.commit()
        db.refresh(attendance)
        
        logger.info(f"Marked attendance for student {attendance_data.student_id}")
        return attendance, "Attendance marked successfully"
    
    @staticmethod
    def get_session_details(db: Session, session_id: int) -> Optional[Dict]:
        """Get detailed information about a session"""
        session = db.query(AttendanceSession).filter(
            AttendanceSession.id == session_id
        ).first()
        
        if not session:
            return None
        
        # Count statistics
        total_students = db.query(func.count(Student.id)).filter(
            Student.class_id == session.class_id
        ).scalar()
        
        present_count = db.query(func.count(Attendance.id)).filter(
            and_(
                Attendance.session_id == session_id,
                Attendance.status == AttendanceStatus.PRESENT
            )
        ).scalar()
        
        late_count = db.query(func.count(Attendance.id)).filter(
            and_(
                Attendance.session_id == session_id,
                Attendance.status == AttendanceStatus.LATE
            )
        ).scalar()
        
        absent_count = db.query(func.count(Attendance.id)).filter(
            and_(
                Attendance.session_id == session_id,
                Attendance.status == AttendanceStatus.ABSENT
            )
        ).scalar()
        
        return {
            "session": session,
            "total_students": total_students,
            "present_count": present_count,
            "late_count": late_count,
            "absent_count": absent_count or (total_students - present_count - late_count)
        }
    
    @staticmethod
    def get_active_sessions(db: Session, class_id: Optional[int] = None):
        """Get all active attendance sessions"""
        query = db.query(AttendanceSession).filter(
            AttendanceSession.is_active == True
        )
        
        if class_id:
            query = query.filter(AttendanceSession.class_id == class_id)
        
        return query.all()
    
    @staticmethod
    def get_session_attendances(db: Session, session_id: int) -> List[Attendance]:
        """Get all attendance records for a session"""
        return db.query(Attendance).filter(
            Attendance.session_id == session_id
        ).all()
    
    @staticmethod
    def is_student_marked(db: Session, session_id: int, student_id: int) -> bool:
        """Check if student already marked in session"""
        return db.query(Attendance).filter(
            and_(
                Attendance.session_id == session_id,
                Attendance.student_id == student_id
            )
        ).first() is not None
    
    @staticmethod
    def get_attendance_report(
        db: Session,
        class_id: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        student_id: Optional[int] = None
    ) -> List[StudentAttendanceDetail]:
        """Generate attendance report"""
        # Build base query
        query = db.query(
            Student.id.label('student_id'),
            Student.roll_number,
            Student.name,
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
        
        # Apply filters
        if class_id:
            query = query.filter(Student.class_id == class_id)
        
        if student_id:
            query = query.filter(Student.id == student_id)
        
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        
        # Group by student
        query = query.group_by(Student.id, Student.roll_number, Student.name)
        
        results = query.all()
        
        # Format response
        report = []
        for r in results:
            total = r.total or 0
            present = r.present or 0
            percentage = (present / total * 100) if total > 0 else 0
            
            report.append(StudentAttendanceDetail(
                student_id=r.student_id,
                roll_number=r.roll_number,
                name=r.name,
                total_sessions=total,
                present=present,
                absent=r.absent or 0,
                late=r.late or 0,
                percentage=round(percentage, 2)
            ))
        
        return report
    
    @staticmethod
    def get_daily_summary(db: Session, class_id: int, target_date: date) -> Dict:
        """Get attendance summary for a specific day"""
        sessions = db.query(AttendanceSession).filter(
            and_(
                AttendanceSession.class_id == class_id,
                func.date(AttendanceSession.started_at) == target_date
            )
        ).all()
        
        if not sessions:
            return {
                "date": target_date,
                "sessions": [],
                "total_sessions": 0
            }
        
        session_summaries = []
        for session in sessions:
            details = AttendanceService.get_session_details(db, session.id)
            session_summaries.append(details)
        
        return {
            "date": target_date,
            "sessions": session_summaries,
            "total_sessions": len(sessions)
        }
