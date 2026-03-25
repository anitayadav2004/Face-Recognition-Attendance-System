from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.class_schema import ClassCreate, ClassUpdate, ClassResponse
from app.services.class_service import ClassService
from sqlalchemy import func
from app.models.student import Student

router = APIRouter(prefix="/classes", tags=["Classes"])

@router.post("/", response_model=ClassResponse, status_code=201)
async def create_class(
    class_data: ClassCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new class"""
    new_class = ClassService.create_class(db, class_data)
    return new_class

@router.get("/", response_model=List[ClassResponse])
async def get_classes(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get list of all classes"""
    classes = ClassService.get_classes(db, skip=skip, limit=limit)
    
    # Add student count to each class
    result = []
    for class_obj in classes:
        student_count = db.query(func.count(Student.id)).filter(
            Student.class_id == class_obj.id
        ).scalar()
        
        class_dict = ClassResponse.model_validate(class_obj).model_dump()
        class_dict['student_count'] = student_count
        result.append(class_dict)
    
    return result

@router.get("/{class_id}", response_model=ClassResponse)
async def get_class(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get class details by ID"""
    class_obj = ClassService.get_class(db, class_id)
    
    if not class_obj:
        raise HTTPException(status_code=404, detail="Class not found")
    
    student_count = db.query(func.count(Student.id)).filter(
        Student.class_id == class_id
    ).scalar()
    
    response = ClassResponse.model_validate(class_obj)
    response.student_count = student_count
    
    return response

@router.put("/{class_id}", response_model=ClassResponse)
async def update_class(
    class_id: int,
    class_data: ClassUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update class information"""
    class_obj = ClassService.update_class(db, class_id, class_data)
    
    if not class_obj:
        raise HTTPException(status_code=404, detail="Class not found")
    
    return class_obj

@router.delete("/{class_id}")
async def delete_class(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a class"""
    success = ClassService.delete_class(db, class_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Class not found")
    
    return {"message": "Class deleted successfully"}
