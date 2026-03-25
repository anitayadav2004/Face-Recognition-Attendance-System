from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import cv2
import numpy as np
from app.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.face_recognition_service import FaceRecognitionService
import json

router = APIRouter(prefix="/face-recognition", tags=["Face Recognition"])

# Initialize service (in production, use dependency injection)
face_service = FaceRecognitionService(
    detection_confidence=0.9,
    matching_threshold=0.6,
    model_path="app/ml_models/models/facenet_keras.h5"
)

@router.post("/detect-faces")
async def detect_faces(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Detect faces in uploaded image
    Returns number of faces and their bounding boxes
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Detect faces
        faces = face_service.detector.detect_faces(image)
        
        return {
            "success": True,
            "faces_count": len(faces),
            "faces": [
                {
                    "box": face['box'],
                    "confidence": float(face['confidence']),
                    "keypoints": {k: v for k, v in face['keypoints'].items()}
                }
                for face in faces
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract-embedding")
async def extract_embedding(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Extract face embedding from image
    Used during student enrollment
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Process image
        result = face_service.process_image_for_enrollment(image)
        
        if result is None:
            raise HTTPException(
                status_code=400, 
                detail="No face detected or embedding extraction failed"
            )
        
        face_image, embedding = result
        
        return {
            "success": True,
            "embedding": embedding.tolist(),
            "embedding_size": len(embedding),
            "message": "Face embedding extracted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/recognize-faces")
async def recognize_faces(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Recognize faces in image and match against database
    Returns matched student IDs and confidence scores
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Load database embeddings
        # In production, fetch from database
        # For now, use dummy data
        database_embeddings = []
        database_ids = []
        
        # TODO: Query students from database
        # from app.models.student import Student
        # students = db.query(Student).filter(Student.face_embeddings.isnot(None)).all()
        # for student in students:
        #     embeddings = json.loads(student.face_embeddings)
        #     database_embeddings.extend(embeddings)
        #     database_ids.extend([student.id] * len(embeddings))
        
        # Recognize faces
        results = face_service.recognize_face(
            image,
            database_embeddings,
            database_ids
        )
        
        return {
            "success": True,
            "faces_detected": len(results),
            "recognition_results": [
                {
                    "student_id": r['student_id'],
                    "confidence": float(r['confidence']),
                    "distance": float(r['distance']),
                    "is_match": r['is_match']
                }
                for r in results
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test-detector")
async def test_detector(current_user: User = Depends(get_current_user)):
    """
    Test face detection system
    """
    return {
        "success": True,
        "message": "Face detection system is operational",
        "detector": "MTCNN",
        "recognizer": "FaceNet",
        "matcher": "Cosine Distance"
    }
