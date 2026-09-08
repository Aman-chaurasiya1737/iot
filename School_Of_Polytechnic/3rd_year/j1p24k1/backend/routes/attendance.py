"""
Attendance Routes
==================
API endpoints for attendance session management and history.
"""

import asyncio
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse

from backend.models.schemas import (
    AttendanceStartRequest,
    AttendanceSessionResponse,
    MessageResponse,
)
from backend.services.auth_service import verify_firebase_token, require_role
from backend.services.attendance_service import attendance_service
from backend.utils.helpers import export_attendance_csv

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/attendance", tags=["Attendance"])


@router.post("/start")
async def start_attendance(
    request: AttendanceStartRequest,
    user=Depends(require_role("teacher")),
):
    """
    Start a new attendance session.

    Opens the camera and begins face recognition for 5 minutes.
    Only teachers can start sessions.
    """
    try:
        loop = asyncio.get_event_loop()
        result = attendance_service.start_session(
            subject_id=request.subject_id,
            teacher_id=user["uid"],
            event_loop=loop,
        )
        return {
            "success": True,
            "message": "Attendance session started",
            "session": result,
        }
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start attendance: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.post("/stop")
async def stop_attendance(
    user=Depends(require_role("teacher")),
):
    """
    Stop the current attendance session.

    Stops the camera and recognition loop.
    """
    try:
        result = attendance_service.stop_session()
        if result is None:
            raise HTTPException(status_code=400, detail="No active session to stop")

        return {
            "success": True,
            "message": "Attendance session stopped",
            "data": result,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to stop attendance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mark-manual")
async def mark_student_manual(
    data: dict,
    user=Depends(require_role("teacher")),
):
    """Manually mark a student present (for teacher override or quick testing)."""
    try:
        from backend.services.student_service import StudentService
        from datetime import datetime
        student_names = StudentService.get_name_map()
        reg_number = data.get("registrationNumber", "12401883")
        subject_id = data.get("subjectId", "IOT301")
        student_name = student_names.get(reg_number, f"Student {reg_number}")

        # Mark in active session if running
        if attendance_service.session_manager.is_session_active():
            attendance_service.session_manager.mark_student(
                registration_number=reg_number,
                name=student_name,
                confidence=0.95,
                frame_number=0,
            )

        # Save record
        attendance_service._save_attendance_record(
            reg_number=reg_number,
            name=student_name,
            confidence=0.96,
            subject_id=subject_id,
        )

        # Broadcast via WebSocket if clients connected
        attendance_service._broadcast_from_thread({
            "type": "student_recognized",
            "data": {
                "registrationNumber": reg_number,
                "name": student_name,
                "confidence": 0.96,
                "time": datetime.now().strftime("%H:%M:%S"),
                "isNew": True,
            },
        })

        return {
            "success": True,
            "message": f"Successfully marked attendance for {student_name} ({reg_number})",
            "student": {"registrationNumber": reg_number, "name": student_name},
        }
    except Exception as e:
        logger.error(f"Manual mark error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_session_status(
    user=Depends(verify_firebase_token),
):
    """Get the current attendance session status."""
    info = attendance_service.session_manager.get_session_info()
    is_active = attendance_service.session_manager.is_session_active()

    return {
        "active": is_active,
        "session": info,
        "results": attendance_service.session_manager.get_session_results() if is_active else [],
    }


@router.get("/history")
async def get_attendance_history(
    subject_id: Optional[str] = Query(None, alias="subjectId"),
    student_id: Optional[str] = Query(None, alias="studentId"),
    date: Optional[str] = Query(None),
    session_id: Optional[str] = Query(None, alias="sessionId"),
    user=Depends(verify_firebase_token),
):
    """
    Get attendance history records with optional filters.

    Students can only see their own records.
    Teachers can see all records.
    """
    try:
        # Students can only view their own records
        if user["role"] == "student":
            # Look up student's registration number
            from backend.firebase.firebase_init import get_firestore
            db = get_firestore()
            user_doc = db.collection("users").document(user["uid"]).get()
            if user_doc.exists:
                student_id = user_doc.to_dict().get("registrationNumber", "")

        records = attendance_service.get_history(
            subject_id=subject_id,
            student_id=student_id,
            date=date,
            session_id=session_id,
        )

        return {
            "success": True,
            "records": records,
            "total": len(records),
        }

    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def get_sessions(
    subject_id: Optional[str] = Query(None, alias="subjectId"),
    user=Depends(require_role("teacher")),
):
    """Get attendance sessions for a teacher."""
    try:
        sessions = attendance_service.get_sessions(
            teacher_id=user["uid"],
            subject_id=subject_id,
        )
        return {"success": True, "sessions": sessions}
    except Exception as e:
        logger.error(f"Error fetching sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{student_id}")
async def get_student_stats(
    student_id: str,
    user=Depends(verify_firebase_token),
):
    """Get attendance statistics for a student."""
    try:
        stats = attendance_service.get_student_attendance_stats(student_id)
        return {"success": True, "stats": stats}
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export")
async def export_attendance(
    subject_id: Optional[str] = Query(None, alias="subjectId"),
    date: Optional[str] = Query(None),
    session_id: Optional[str] = Query(None, alias="sessionId"),
    user=Depends(require_role("teacher")),
):
    """
    Export attendance records as a CSV file.

    Returns a downloadable CSV file.
    """
    try:
        records = attendance_service.get_history(
            subject_id=subject_id,
            date=date,
            session_id=session_id,
        )

        csv_content = export_attendance_csv(records)
        filename = f"attendance_{date or 'all'}.csv"

        return StreamingResponse(
            iter([csv_content]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as e:
        logger.error(f"Export error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/session/submit")
async def submit_attendance_session(
    data: dict,
    user=Depends(require_role("teacher")),
):
    """
    Submit and finalize an attendance session:
    - Commits recognized students and manual marks to Firestore / database.
    - Increments professor's completedClasses counter.
    - Saves session as completed.
    """
    try:
        from backend.services.local_store import local_store
        from datetime import datetime
        import uuid

        subject_id = data.get("subjectId", "IOT301")
        teacher_id = user.get("uid") or user.get("registrationNumber") or "12345"
        records = data.get("records", [])

        # Stop session if still running
        if attendance_service.session_manager.is_session_active():
            attendance_service.stop_session()

        session_id = data.get("sessionId") or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        date_str = datetime.now().strftime("%Y-%m-%d")
        time_str = datetime.now().strftime("%H:%M:%S")

        # Save session document
        session_obj = {
            "sessionId": session_id,
            "subjectId": subject_id,
            "teacherId": teacher_id,
            "startTime": datetime.now().isoformat(),
            "endTime": datetime.now().isoformat(),
            "status": "completed",
            "markedCount": len(records),
        }
        local_store.add_session(session_obj)

        # Commit student records
        saved_count = 0
        for r in records:
            reg = str(r.get("registrationNumber", "")).strip()
            name = str(r.get("name", "")).strip() or f"Student {reg}"
            rec_id = f"att_{reg}_{session_id}"
            att_data = {
                "id": rec_id,
                "studentId": reg,
                "studentName": name,
                "subjectId": subject_id,
                "sessionId": session_id,
                "date": date_str,
                "time": r.get("time", time_str),
                "status": "present",
                "confidence": r.get("confidence", 0.95),
            }
            local_store.add_attendance(att_data)
            saved_count += 1

        # Increment professor completedClasses count
        completed = local_store.increment_completed_classes(teacher_id)

        # Try to sync to Firestore if initialized
        try:
            from backend.firebase.firebase_init import get_firestore
            db = get_firestore()
            db.collection("attendance_sessions").document(session_id).set(session_obj)
            for r in records:
                reg = str(r.get("registrationNumber", "")).strip()
                db.collection("attendance_records").document(f"att_{reg}_{session_id}").set({
                    "studentId": reg,
                    "studentName": r.get("name", ""),
                    "subjectId": subject_id,
                    "sessionId": session_id,
                    "date": date_str,
                    "time": time_str,
                    "status": "present",
                })
            db.collection("professors").document(teacher_id).set({
                "completedClasses": completed
            }, merge=True)
            logger.info(f"Attendance session synced to Firestore for session {session_id}")
        except Exception as fe:
            logger.info(f"Firestore sync skipped or not connected ({fe}), stored locally.")

        return {
            "success": True,
            "message": f"Attendance successfully submitted! {saved_count} student(s) marked present. Lecture marked complete.",
            "sessionId": session_id,
            "markedCount": saved_count,
            "completedClasses": completed,
        }
    except Exception as e:
        logger.error(f"Failed to submit attendance session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/professor-stats/{teacher_id}")
async def get_professor_stats(
    teacher_id: str,
    user=Depends(require_role("teacher")),
):
    """Get assigned and completed classes for professor."""
    try:
        from backend.services.local_store import local_store
        stats = local_store.get_professor_stats(teacher_id)
        return {"success": True, "stats": stats}
    except Exception as e:
        logger.error(f"Error fetching professor stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
