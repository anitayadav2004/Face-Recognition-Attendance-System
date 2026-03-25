from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
import json

class StudentBase(BaseModel):
    roll_number: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    class_id: int

class StudentCreate(StudentBase):
    pass

class StudentUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    class_id: Optional[int] = None

class StudentEnrollFace(BaseModel):
    student_id: int
    # Face images will be sent as files separately

class StudentResponse(StudentBase):
    id: int
    photo_urls: Optional[List[str]] = None
    has_face_data: bool = False
    created_at: datetime

    @field_validator("photo_urls", mode="before")
    def convert_photo_urls(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except:
                return []
        return v
    
    class Config:
        from_attributes = True

class StudentDetailResponse(StudentResponse):
    face_count: int = 0
    class_name: Optional[str] = None

class BulkStudentCreate(BaseModel):
    students: List[StudentCreate]