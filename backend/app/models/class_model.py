from sqlalchemy import Column, Integer, String, DateTime, Time
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Class(Base):
    __tablename__ = "classes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    section = Column(String(10), nullable=True)
    schedule_time = Column(Time, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    students = relationship("Student", back_populates="class_obj")
    attendances = relationship("Attendance", back_populates="class_obj")