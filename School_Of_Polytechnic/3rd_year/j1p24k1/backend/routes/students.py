"""
Student Routes
===============
CRUD API endpoints for the students collection.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends

from backend.models.schemas import StudentCreate, StudentUpdate, MessageResponse
from backend.services.auth_service import verify_firebase_token, require_role
from backend.services.student_service import StudentService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/students", tags=["Students"])


@router.get("/")
async def get_all_students(
    user=Depends(verify_firebase_token),
):
    """Get all registered students."""
    try:
        students = StudentService.get_all()
        return {"success": True, "students": students, "total": len(students)}
    except Exception as e:
        logger.error(f"Error fetching students: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{registration_number}")
async def get_student(
    registration_number: str,
    user=Depends(verify_firebase_token),
):
    """Get a single student by registration number."""
    try:
        student = StudentService.get_by_id(registration_number)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        return {"success": True, "student": student}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching student: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/")
async def create_student(
    student: StudentCreate,
    user=Depends(require_role("teacher")),
):
    """Create a new student record."""
    try:
        result = StudentService.create(student.model_dump(by_alias=True))
        return {"success": True, "message": "Student created", "student": result}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating student: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{registration_number}")
async def update_student(
    registration_number: str,
    student: StudentUpdate,
    user=Depends(require_role("teacher")),
):
    """Update an existing student record."""
    try:
        update_data = student.model_dump(by_alias=True, exclude_none=True)
        result = StudentService.update(registration_number, update_data)
        return {"success": True, "message": "Student updated", "student": result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating student: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{registration_number}")
async def delete_student(
    registration_number: str,
    user=Depends(require_role("teacher")),
):
    """Delete a student record."""
    try:
        StudentService.delete(registration_number)
        return MessageResponse(message=f"Student {registration_number} deleted")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting student: {e}")
        raise HTTPException(status_code=500, detail=str(e))
