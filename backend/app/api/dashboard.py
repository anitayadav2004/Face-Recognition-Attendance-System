from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
import io
import csv
from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.dashboard import (
    DashboardStats, ClassAttendanceTrend, StudentPerformance,
    AttendanceHeatmap, MonthlyReport, LowAttendanceAlert,
    NotificationCreate
)
from app.services.dashboard_service import DashboardService
from app.services.notification_service import NotificationService
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get overall dashboard statistics"""
    try:
        stats = DashboardService.get_dashboard_stats(db)
        return stats
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/class-trend/{class_id}", response_model=ClassAttendanceTrend)
async def get_class_trend(
    class_id: int,
    days: int = Query(30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get attendance trend for a specific class"""
    try:
        trend = DashboardService.get_class_attendance_trend(db, class_id, days)
        
        if not trend:
            raise HTTPException(status_code=404, detail="Class not found")
        
        return trend
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting class trend: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/student-performance", response_model=List[StudentPerformance])
async def get_student_performance(
    class_id: Optional[int] = None,
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get top performing students"""
    try:
        performance = DashboardService.get_student_performance(db, class_id, limit)
        return performance
    except Exception as e:
        logger.error(f"Error getting student performance: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/heatmap/{class_id}", response_model=AttendanceHeatmap)
async def get_attendance_heatmap(
    class_id: int,
    days: int = Query(30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get attendance heatmap for visualization"""
    try:
        heatmap = DashboardService.get_attendance_heatmap(db, class_id, days)
        
        if not heatmap:
            raise HTTPException(status_code=404, detail="Class not found")
        
        return heatmap
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting heatmap: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/low-attendance-alerts", response_model=List[LowAttendanceAlert])
async def get_low_attendance_alerts(
    threshold: float = Query(75.0, ge=0, le=100),
    days: int = Query(30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get students with low attendance"""
    try:
        alerts = DashboardService.get_low_attendance_alerts(db, threshold, days)
        return alerts
    except Exception as e:
        logger.error(f"Error getting low attendance alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/monthly-report", response_model=MonthlyReport)
async def get_monthly_report(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2020, le=2030),
    class_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate comprehensive monthly report"""
    try:
        report = DashboardService.generate_monthly_report(db, month, year, class_id)
        return report
    except Exception as e:
        logger.error(f"Error generating monthly report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/export-monthly-report")
async def export_monthly_report(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2020, le=2030),
    class_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export monthly report as CSV"""
    try:
        from app.services.attendance_service import AttendanceService
        
        # Generate report data
        report_data = AttendanceService.get_attendance_report(
            db,
            class_id=class_id,
            start_date=date(year, month, 1),
            end_date=date(year, month, 28)  # Simplified
        )
        
        # Create CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow([
            'Roll Number', 'Name', 'Total Sessions', 
            'Present', 'Absent', 'Late', 'Percentage'
        ])
        
        # Write data
        for student in report_data:
            writer.writerow([
                student.roll_number,
                student.name,
                student.total_sessions,
                student.present,
                student.absent,
                student.late,
                student.percentage
            ])
        
        # Create response
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=report_{year}_{month}.csv"
            }
        )
        
    except Exception as e:
        logger.error(f"Error exporting report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/notifications")
async def create_notification(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create notifications"""
    try:
        notifications = NotificationService.create_notification(db, notification_data)
        return {
            "success": True,
            "message": f"Created {len(notifications)} notifications"
        }
    except Exception as e:
        logger.error(f"Error creating notification: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/notifications")
async def get_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user notifications"""
    try:
        notifications = NotificationService.get_user_notifications(
            db, current_user.id, unread_only
        )
        
        return {
            "notifications": [
                {
                    "id": n.id,
                    "title": n.title,
                    "message": n.message,
                    "type": n.notification_type,
                    "is_read": n.is_read,
                    "created_at": n.created_at
                }
                for n in notifications
            ],
            "unread_count": sum(1 for n in notifications if not n.is_read)
        }
    except Exception as e:
        logger.error(f"Error getting notifications: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark notification as read"""
    try:
        success = NotificationService.mark_as_read(db, notification_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        return {"success": True, "message": "Notification marked as read"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking notification: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/send-low-attendance-alerts")
async def send_low_attendance_alerts(
    threshold: float = Query(75.0, ge=0, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Send low attendance alerts to admins"""
    try:
        NotificationService.create_low_attendance_alerts(db, threshold)
        return {
            "success": True,
            "message": "Low attendance alerts sent"
        }
    except Exception as e:
        logger.error(f"Error sending alerts: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))