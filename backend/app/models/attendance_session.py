from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Time
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)
    session_name = Column(String(200), nullable=False)
    started_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    schedule_time = Column(Time, nullable=True)
    
    # Relationships
    class_obj = relationship("Class")
    user = relationship("User")
    attendances = relationship("Attendance", back_populates="session")