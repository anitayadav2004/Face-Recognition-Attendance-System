from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.class_model import Class
from app.schemas.class_schema import ClassCreate, ClassUpdate
import logging

logger = logging.getLogger(__name__)

class ClassService:
    """Service for class management operations"""
    
    @staticmethod
    def create_class(db: Session, class_data: ClassCreate) -> Class:
        """Create a new class"""
        new_class = Class(**class_data.model_dump())
        db.add(new_class)
        db.commit()
        db.refresh(new_class)
        
        logger.info(f"Created class: {new_class.name} (ID: {new_class.id})")
        return new_class
    
    @staticmethod
    def get_class(db: Session, class_id: int) -> Optional[Class]:
        """Get class by ID"""
        return db.query(Class).filter(Class.id == class_id).first()
    
    @staticmethod
    def get_classes(db: Session, skip: int = 0, limit: int = 100) -> List[Class]:
        """Get list of all classes"""
        return db.query(Class).offset(skip).limit(limit).all()
    
    @staticmethod
    def update_class(
        db: Session,
        class_id: int,
        class_data: ClassUpdate
    ) -> Optional[Class]:
        """Update class information"""
        class_obj = db.query(Class).filter(Class.id == class_id).first()
        
        if not class_obj:
            return None
        
        update_data = class_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(class_obj, field, value)
        
        db.commit()
        db.refresh(class_obj)
        
        logger.info(f"Updated class: {class_obj.name} (ID: {class_obj.id})")
        return class_obj
    
    @staticmethod
    def delete_class(db: Session, class_id: int) -> bool:
        """Delete a class"""
        class_obj = db.query(Class).filter(Class.id == class_id).first()
        
        if not class_obj:
            return False
        
        db.delete(class_obj)
        db.commit()
        
        logger.info(f"Deleted class: {class_obj.name} (ID: {class_obj.id})")
        return True