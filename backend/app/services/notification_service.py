from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.models.notification import Notification
from app.models.user import User
from app.schemas.dashboard import NotificationCreate
import logging

logger = logging.getLogger(__name__)

class NotificationService:
    """Service for managing notifications"""
    
    @staticmethod
    def create_notification(
        db: Session,
        notification_data: NotificationCreate
    ) -> List[Notification]:
        """Create notifications for multiple recipients"""
        notifications = []
        
        for recipient_id in notification_data.recipients:
            notification = Notification(
                title=notification_data.title,
                message=notification_data.message,
                notification_type=notification_data.notification_type,
                recipient_id=recipient_id,
                sent_email=notification_data.send_email,
                sent_sms=notification_data.send_sms
            )
            
            db.add(notification)
            notifications.append(notification)
        
        db.commit()
        
        # TODO: Send actual email/SMS if requested
        if notification_data.send_email:
            NotificationService._send_email_notifications(notifications)
        
        if notification_data.send_sms:
            NotificationService._send_sms_notifications(notifications)
        
        logger.info(f"Created {len(notifications)} notifications")
        return notifications
    
    @staticmethod
    def _send_email_notifications(notifications: List[Notification]):
        """Send email notifications (placeholder)"""
        # TODO: Implement email sending (SMTP, SendGrid, etc.)
        logger.info(f"Would send {len(notifications)} email notifications")
    
    @staticmethod
    def _send_sms_notifications(notifications: List[Notification]):
        """Send SMS notifications (placeholder)"""
        # TODO: Implement SMS sending (Twilio, etc.)
        logger.info(f"Would send {len(notifications)} SMS notifications")
    
    @staticmethod
    def get_user_notifications(
        db: Session,
        user_id: int,
        unread_only: bool = False
    ) -> List[Notification]:
        """Get notifications for a user"""
        query = db.query(Notification).filter(Notification.recipient_id == user_id)
        
        if unread_only:
            query = query.filter(Notification.is_read == False)
        
        return query.order_by(Notification.created_at.desc()).all()
    
    @staticmethod
    def mark_as_read(db: Session, notification_id: int) -> bool:
        """Mark notification as read"""
        notification = db.query(Notification).filter(Notification.id == notification_id).first()
        
        if not notification:
            return False
        
        notification.is_read = True
        notification.read_at = datetime.now()
        db.commit()
        
        return True
    
    @staticmethod
    def create_low_attendance_alerts(db: Session, threshold: float = 75.0):
        """Create notifications for low attendance students"""
        from app.services.dashboard_service import DashboardService
        
        alerts = DashboardService.get_low_attendance_alerts(db, threshold)
        
        # Get all admin users
        admins = db.query(User).filter(User.role.in_(['admin', 'super_admin'])).all()
        admin_ids = [admin.id for admin in admins]
        
        if alerts and admin_ids:
            # Create notification
            message = f"{len(alerts)} students have attendance below {threshold}%:\n"
            message += "\n".join([f"- {alert.name} ({alert.roll_number}): {alert.attendance_percentage}%" for alert in alerts[:5]])
            
            if len(alerts) > 5:
                message += f"\n... and {len(alerts) - 5} more"
            
            NotificationService.create_notification(
                db,
                NotificationCreate(
                    title="Low Attendance Alert",
                    message=message,
                    notification_type="warning",
                    recipients=admin_ids,
                    send_email=True
                )
            )