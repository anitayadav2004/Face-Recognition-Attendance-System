from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from datetime import date, datetime

class DashboardStats(BaseModel):
    total_students: int
    total_classes: int
    total_sessions_today: int
    total_sessions_this_month: int
    average_attendance_today: float
    average_attendance_week: float
    average_attendance_month: float
    students_present_today: int
    students_absent_today: int

class ClassAttendanceTrend(BaseModel):
    class_id: int
    class_name: str
    dates: List[str]
    attendance_percentages: List[float]
    present_counts: List[int]
    absent_counts: List[int]

class StudentPerformance(BaseModel):
    student_id: int
    name: str
    roll_number: str
    total_sessions: int
    present: int
    absent: int
    late: int
    percentage: float
    trend: str  # "improving", "declining", "stable"
    last_7_days: List[bool]  # True = present, False = absent

class AttendanceHeatmap(BaseModel):
    class_id: int
    class_name: str
    dates: List[str]
    students: List[Dict[str, Any]]  # [{name, roll, daily_attendance: [1,0,1,1...]}]

class MonthlyReport(BaseModel):
    month: str
    year: int
    class_id: Optional[int]
    total_sessions: int
    total_students: int
    overall_percentage: float
    class_wise_stats: List[Dict]
    daily_averages: List[float]

class LowAttendanceAlert(BaseModel):
    student_id: int
    name: str
    roll_number: str
    class_name: str
    attendance_percentage: float
    absent_days: int
    last_present: Optional[datetime]

class NotificationCreate(BaseModel):
    title: str
    message: str
    notification_type: str  # "info", "warning", "success", "error"
    recipients: List[int]  # user IDs or student IDs
    send_email: bool = False
    send_sms: bool = False