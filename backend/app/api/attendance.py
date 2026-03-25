from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import cv2
import numpy as np
from datetime import date, datetime, timedelta
from app.database import get_db
from app.core.dependencies import get_current_user, get_current_active_admin
from app.models.attendance import AttendanceStatus
from app.models.user import User
from app.schemas.attendance import (
    AttendanceSessionCreate, AttendanceSessionResponse,
    AttendanceMarkRequest, AttendanceMarkResponse,
    AttendanceReportRequest, StudentAttendanceDetail,
    FaceRecognitionResult
)
from app.services.attendance_service import AttendanceService
from app.services.student_service import StudentService
from app.services.face_recognition_service import FaceRecognitionService
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/attendance", tags=["Attendance"])

# Initialize face recognition service
face_service = FaceRecognitionService(
    detection_confidence=0.9,
    matching_threshold=0.6
)

@router.post("/sessions/", response_model=AttendanceSessionResponse, status_code=201)
async def create_session(
    session_data: AttendanceSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new attendance session"""
    try:
        session = AttendanceService.create_session(db, session_data, current_user.id)
        
        # Get additional details
        details = AttendanceService.get_session_details(db, session.id)
        
        return AttendanceSessionResponse(
            id=session.id,
            class_id=session.class_id,
            class_name=session.class_obj.name,
            session_name=session.session_name,
            started_by=session.started_by,
            started_by_name=session.user.full_name,
            started_at=session.started_at,
            ended_at=session.ended_at,
            is_active=session.is_active,
            total_students=details['total_students'],
            present_count=details['present_count'],
            absent_count=details['absent_count'],
            late_count=details['late_count']
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create session")

@router.get("/sessions/active", response_model=List[AttendanceSessionResponse])
async def get_active_sessions(
    class_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all active attendance sessions"""
    sessions = AttendanceService.get_active_sessions(db, class_id)
    
    response = []
    for session in sessions:
        details = AttendanceService.get_session_details(db, session.id)
        
        response.append(AttendanceSessionResponse(
            id=session.id,
            class_id=session.class_id,
            class_name=session.class_obj.name,
            session_name=session.session_name,
            started_by=session.started_by,
            started_by_name=session.user.full_name,
            started_at=session.started_at,
            ended_at=session.ended_at,
            is_active=session.is_active,
            total_students=details['total_students'],
            present_count=details['present_count'],
            absent_count=details['absent_count'],
            late_count=details['late_count']
        ))
    
    return response

@router.post("/sessions/{session_id}/end")
async def end_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """End an active attendance session"""
    try:
        success = AttendanceService.end_session(db, session_id, current_user.id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {"success": True, "message": "Session ended successfully"}
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error ending session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to end session")

@router.post("/mark", response_model=AttendanceMarkResponse)
async def mark_attendance(
    attendance_data: AttendanceMarkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark attendance manually"""
    try:
        attendance, message = AttendanceService.mark_attendance(
            db, attendance_data, current_user.id
        )
        
        return AttendanceMarkResponse(
            id=attendance.id,
            student_id=attendance.student_id,
            student_name=attendance.student.name,
            roll_number=attendance.student.roll_number,
            status=attendance.status,
            confidence_score=attendance.confidence_score,
            marked_at=attendance.created_at,
            is_manual=attendance.is_manual
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error marking attendance: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/recognize-and-mark", response_model=FaceRecognitionResult)
async def recognize_and_mark(
    session_id: int = Query(..., description="Attendance session ID"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Recognize face and automatically mark attendance
    Real-time attendance marking endpoint
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Get session details
        session_details = AttendanceService.get_session_details(db, session_id)
        if not session_details:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = session_details['session']
        if not session.is_active:
            raise HTTPException(status_code=400, detail="Session is not active")
        
        # Get all students' embeddings for this class
        database_embeddings, student_ids = StudentService.get_all_embeddings(
            db, class_id=session.class_id
        )
        
        if not database_embeddings:
            return FaceRecognitionResult(
                student_id=None,
                student_name=None,
                roll_number=None,
                confidence=0.0,
                is_match=False,
                message="No enrolled students found in this class"
            )
        
        # Recognize face
        results = face_service.recognize_face(
            image,
            database_embeddings,
            student_ids
        )
        
        if not results or len(results) == 0:
            return FaceRecognitionResult(
                student_id=None,
                student_name=None,
                roll_number=None,
                confidence=0.0,
                is_match=False,
                message="No face detected in image"
            )
        
        # Get best match
        best_match = results[0]
        
        if not best_match['is_match']:
            return FaceRecognitionResult(
                student_id=None,
                student_name=None,
                roll_number=None,
                confidence=best_match['confidence'],
                is_match=False,
                message=f"Face detected but no match found (confidence: {best_match['confidence']:.1f}%)"
            )
        
        # Get student details
        student = StudentService.get_student(db, best_match['student_id'])
        
        # Check if already marked
        already_marked = AttendanceService.is_student_marked(
            db, session_id, student.id
        )
        
        if already_marked:
            return FaceRecognitionResult(
                student_id=student.id,
                student_name=student.name,
                roll_number=student.roll_number,
                confidence=best_match['confidence'],
                is_match=True,
                already_marked=True,
                message=f"{student.name} already marked in this session"
            )
        
        # Mark attendance
        attendance_request = AttendanceMarkRequest(
            session_id=session_id,
            student_id=student.id,
            status=AttendanceStatus.PRESENT,
            confidence_score=best_match['confidence'],
            is_manual=False
        )
        
        attendance, msg = AttendanceService.mark_attendance(db, attendance_request)
        
        return FaceRecognitionResult(
            student_id=student.id,
            student_name=student.name,
            roll_number=student.roll_number,
            confidence=best_match['confidence'],
            is_match=True,
            already_marked=False,
            message=f"Attendance marked for {student.name}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in face recognition: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/attendances", response_model=List[AttendanceMarkResponse])
async def get_session_attendances(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all attendance records for a session"""
    attendances = AttendanceService.get_session_attendances(db, session_id)
    
    return [
        AttendanceMarkResponse(
            id=att.id,
            student_id=att.student_id,
            student_name=att.student.name,
            roll_number=att.student.roll_number,
            status=att.status,
            confidence_score=att.confidence_score,
            marked_at=att.created_at,
            is_manual=att.is_manual
        )
        for att in attendances
    ]

@router.post("/reports", response_model=List[StudentAttendanceDetail])
async def get_attendance_report(
    report_request: AttendanceReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate attendance report"""
    report = AttendanceService.get_attendance_report(
        db,
        class_id=report_request.class_id,
        start_date=report_request.start_date,
        end_date=report_request.end_date,
        student_id=report_request.student_id
    )
    
    return report

@router.get("/daily-summary")
async def get_daily_summary(
    class_id: int,
    target_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get attendance summary for a specific day"""
    if not target_date:
        target_date = date.today()
    
    summary = AttendanceService.get_daily_summary(db, class_id, target_date)
    return summary