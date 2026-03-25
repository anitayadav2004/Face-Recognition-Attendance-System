from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date, time
from app.models.attendance import AttendanceStatus

class AttendanceSessionCreate(BaseModel):
    class_id: int
    session_name: Optional[str] = "Regular Attendance"
    schedule_time: Optional[time] = None

class AttendanceSessionResponse(BaseModel):
    id: int
    class_id: int
    class_name: str
    session_name: str
    started_by: int
    started_by_name: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    is_active: bool
    total_students: int
    present_count: int
    absent_count: int
    late_count: int
    
    class Config:
        from_attributes = True

class AttendanceMarkRequest(BaseModel):
    session_id: int
    student_id: int
    status: AttendanceStatus = AttendanceStatus.PRESENT
    confidence_score: Optional[float] = None
    image_url: Optional[str] = None
    is_manual: bool = False

class AttendanceMarkResponse(BaseModel):
    id: int
    student_id: int
    student_name: str
    roll_number: str
    status: AttendanceStatus
    confidence_score: Optional[float]
    marked_at: datetime
    is_manual: bool
    
    class Config:
        from_attributes = True

class AttendanceReportRequest(BaseModel):
    class_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    student_id: Optional[int] = None

class AttendanceStats(BaseModel):
    total_classes: int
    present: int
    absent: int
    late: int
    attendance_percentage: float

class StudentAttendanceDetail(BaseModel):
    student_id: int
    roll_number: str
    name: str
    total_sessions: int
    present: int
    absent: int
    late: int
    percentage: float

class FaceRecognitionResult(BaseModel):
    student_id: Optional[int]
    student_name: Optional[str]
    roll_number: Optional[str]
    confidence: float
    is_match: bool
    already_marked: bool = False
    message: str