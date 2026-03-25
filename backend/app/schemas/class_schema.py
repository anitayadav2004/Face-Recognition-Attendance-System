from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, time

class ClassBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    section: Optional[str] = Field(None, max_length=10)
    schedule_time: Optional[time] = None

class ClassCreate(ClassBase):
    pass

class ClassUpdate(BaseModel):
    name: Optional[str] = None
    section: Optional[str] = None
    schedule_time: Optional[time] = None

class ClassResponse(ClassBase):
    id: int
    created_at: datetime
    student_count: int = 0
    
    class Config:
        from_attributes = True