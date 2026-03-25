from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional, Tuple
import json
import numpy as np
from app.models.student import Student
from app.models.class_model import Class
from app.schemas.student import StudentCreate, StudentUpdate
import logging

logger = logging.getLogger(__name__)

class StudentService:
    """Service for student management operations"""
    
    @staticmethod
    def create_student(db: Session, student_data: StudentCreate) -> Student:
        """Create a new student"""
        # Check if roll number already exists
        existing = db.query(Student).filter(
            Student.roll_number == student_data.roll_number
        ).first()
        
        if existing:
            raise ValueError(f"Student with roll number {student_data.roll_number} already exists")
        
        # Check if class exists
        class_exists = db.query(Class).filter(Class.id == student_data.class_id).first()
        if not class_exists:
            raise ValueError(f"Class with ID {student_data.class_id} does not exist")
        
        student = Student(**student_data.model_dump())
        db.add(student)
        db.commit()
        db.refresh(student)
        
        logger.info(f"Created student: {student.name} (ID: {student.id})")
        return student
    
    @staticmethod
    def get_student(db: Session, student_id: int) -> Optional[Student]:
        """Get student by ID"""
        return db.query(Student).filter(Student.id == student_id).first()
    
    @staticmethod
    def get_student_by_roll(db: Session, roll_number: str) -> Optional[Student]:
        """Get student by roll number"""
        return db.query(Student).filter(Student.roll_number == roll_number).first()
    
    @staticmethod
    def get_students(
        db: Session, 
        skip: int = 0, 
        limit: int = 100,
        class_id: Optional[int] = None,
        search: Optional[str] = None
    ) -> Tuple[List[Student], int]:
        """Get list of students with filters"""
        query = db.query(Student)
        
        if class_id:
            query = query.filter(Student.class_id == class_id)
        
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                (Student.name.like(search_pattern)) |
                (Student.roll_number.like(search_pattern))
            )
        
        total = query.count()
        students = query.offset(skip).limit(limit).all()
        
        return students, total
    
    @staticmethod
    def update_student(
        db: Session, 
        student_id: int, 
        student_data: StudentUpdate
    ) -> Optional[Student]:
        """Update student information"""
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            return None
        
        update_data = student_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(student, field, value)
        
        db.commit()
        db.refresh(student)
        
        logger.info(f"Updated student: {student.name} (ID: {student.id})")
        return student
    
    @staticmethod
    def delete_student(db: Session, student_id: int) -> bool:
        """Delete a student"""
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            return False
        
        db.delete(student)
        db.commit()
        
        logger.info(f"Deleted student: {student.name} (ID: {student.id})")
        return True
    
    @staticmethod
    def store_face_embeddings(
        db: Session,
        student_id: int,
        embeddings: List[np.ndarray],
        photo_urls: List[str]
    ) -> bool:
        """Store face embeddings for a student"""
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student:
            return False
        
        # Convert embeddings to list format for JSON storage
        embeddings_list = [emb.tolist() for emb in embeddings]
        
        # Store embeddings
        student.face_embeddings = json.dumps(embeddings_list)
        student.photo_urls = json.dumps(photo_urls)
        
        db.commit()
        db.refresh(student)
        
        logger.info(f"Stored {len(embeddings)} face embeddings for student {student.name}")
        return True
    
    @staticmethod
    def get_face_embeddings(db: Session, student_id: int) -> Optional[List[np.ndarray]]:
        """Get face embeddings for a student"""
        student = db.query(Student).filter(Student.id == student_id).first()
        
        if not student or not student.face_embeddings:
            return None
        
        embeddings_list = json.loads(student.face_embeddings)
        embeddings = [np.array(emb) for emb in embeddings_list]
        
        return embeddings
    
    @staticmethod
    def get_all_embeddings(db: Session, class_id: Optional[int] = None):
        """Get all student embeddings for recognition"""
        query = db.query(Student).filter(Student.face_embeddings.isnot(None))
        
        if class_id:
            query = query.filter(Student.class_id == class_id)
        
        students = query.all()
        
        all_embeddings = []
        student_ids = []
        
        for student in students:
            if student.face_embeddings:
                embeddings_list = json.loads(student.face_embeddings)
                for emb in embeddings_list:
                    all_embeddings.append(np.array(emb))
                    student_ids.append(student.id)
        
        return all_embeddings, student_ids