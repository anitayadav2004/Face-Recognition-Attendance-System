from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import cv2
import numpy as np
import json
from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.student import (
    StudentCreate, StudentUpdate, StudentResponse, 
    StudentDetailResponse, BulkStudentCreate
)
from app.services.student_service import StudentService
from app.services.face_recognition_service import FaceRecognitionService
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/students", tags=["Students"])

# Initialize face recognition service
face_service = FaceRecognitionService(
    detection_confidence=0.9,
    matching_threshold=0.6
)

@router.post("/", response_model=StudentResponse, status_code=201)
async def create_student(
    student: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new student"""
    try:
        new_student = StudentService.create_student(db, student)
        return new_student
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating student: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create student")

@router.get("/", response_model=dict)
async def get_students(
    skip: int = 0,
    limit: int = 100,
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get list of students with pagination and filters"""
    students, total = StudentService.get_students(
        db, skip=skip, limit=limit, class_id=class_id, search=search
    )
    
    # Add additional info
    student_responses = []
    for student in students:
        student_dict = StudentResponse.model_validate(student).model_dump()
        student_dict['has_face_data'] = bool(student.face_embeddings)
        student_responses.append(student_dict)
    
    return {
        "students": student_responses,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.get("/{student_id}", response_model=StudentDetailResponse)
async def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get student details by ID"""
    student = StudentService.get_student(db, student_id)
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Calculate face count
    face_count = 0
    if student.face_embeddings:
        embeddings = json.loads(student.face_embeddings)
        face_count = len(embeddings)
    
    # Get class name
    class_name = student.class_obj.name if student.class_obj else None
    
    response = StudentDetailResponse.model_validate(student)
    response.face_count = face_count
    response.class_name = class_name
    
    return response

@router.put("/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: int,
    student_data: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update student information"""
    student = StudentService.update_student(db, student_id, student_data)
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    return student

@router.delete("/{student_id}")
async def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a student"""
    success = StudentService.delete_student(db, student_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Student not found")
    
    return {"message": "Student deleted successfully"}

@router.post("/{student_id}/enroll-face")
async def enroll_student_face(
    student_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Enroll student face with multiple photos
    Accepts 3-10 images for better accuracy
    """
    try:
        # Validate student exists
        student = StudentService.get_student(db, student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        
        # Validate number of images
        if len(files) < 3:
            raise HTTPException(
                status_code=400,
                detail="Please upload at least 3 face images"
            )
        
        if len(files) > 10:
            raise HTTPException(
                status_code=400,
                detail="Maximum 10 images allowed"
            )
        
        embeddings = []
        photo_urls = []
        processed_count = 0
        
        # Process each image
        for i, file in enumerate(files):
            try:
                # Read image
                contents = await file.read()
                nparr = np.frombuffer(contents, np.uint8)
                image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if image is None:
                    logger.warning(f"Failed to decode image {i+1}")
                    continue
                
                # Process image for enrollment
                result = face_service.process_image_for_enrollment(image)
                
                if result is None:
                    logger.warning(f"No face detected in image {i+1}")
                    continue
                
                face_image, embedding = result
                embeddings.append(embedding)
                
                # Save photo (in production, upload to cloud storage)
                photo_url = f"student_{student_id}_photo_{i+1}.jpg"
                photo_urls.append(photo_url)
                
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing image {i+1}: {str(e)}")
                continue
        
        # Check if we got enough embeddings
        if processed_count < 3:
            raise HTTPException(
                status_code=400,
                detail=f"Only {processed_count} faces detected. Need at least 3 clear face images"
            )
        
        # Store embeddings in database
        success = StudentService.store_face_embeddings(
            db, student_id, embeddings, photo_urls
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to store face data")
        
        return {
            "success": True,
            "message": "Face enrollment successful",
            "student_id": student_id,
            "faces_enrolled": processed_count,
            "embeddings_stored": len(embeddings)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in face enrollment: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{student_id}/face-data")
async def delete_face_data(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete face data for a student (for re-enrollment)"""
    student = StudentService.get_student(db, student_id)
    
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    student.face_embeddings = None
    student.photo_urls = None
    db.commit()
    
    return {
        "success": True,
        "message": "Face data deleted successfully"
    }

@router.post("/bulk-create")
async def bulk_create_students(
    bulk_data: BulkStudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create multiple students at once"""
    created = []
    failed = []
    
    for student_data in bulk_data.students:
        try:
            student = StudentService.create_student(db, student_data)
            created.append(student.id)
        except Exception as e:
            failed.append({
                "roll_number": student_data.roll_number,
                "error": str(e)
            })
    
    return {
        "success": True,
        "created": len(created),
        "failed": len(failed),
        "created_ids": created,
        "failed_details": failed
    }
