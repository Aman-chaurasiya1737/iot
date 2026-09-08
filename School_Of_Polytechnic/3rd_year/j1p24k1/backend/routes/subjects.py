"""
Subject Routes
===============
API endpoints for the subjects collection.
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query

from backend.models.schemas import SubjectCreate
from backend.services.auth_service import verify_firebase_token, require_role
from backend.services.subject_service import SubjectService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/subjects", tags=["Subjects"])


@router.get("/")
async def get_all_subjects(
    teacher_id: Optional[str] = Query(None, alias="teacherId"),
    user=Depends(verify_firebase_token),
):
    """Get all subjects, optionally filtered by teacher."""
    try:
        subjects = SubjectService.get_all(teacher_id=teacher_id)
        return {"success": True, "subjects": subjects, "total": len(subjects)}
    except Exception as e:
        logger.error(f"Error fetching subjects: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{subject_id}")
async def get_subject(
    subject_id: str,
    user=Depends(verify_firebase_token),
):
    """Get a single subject by ID."""
    try:
        subject = SubjectService.get_by_id(subject_id)
        if not subject:
            raise HTTPException(status_code=404, detail="Subject not found")
        return {"success": True, "subject": subject}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching subject: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/")
async def create_subject(
    subject: SubjectCreate,
    user=Depends(require_role("teacher")),
):
    """Create a new subject."""
    try:
        result = SubjectService.create(subject.model_dump(by_alias=True))
        return {"success": True, "message": "Subject created", "subject": result}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating subject: {e}")
        raise HTTPException(status_code=500, detail=str(e))
