"""
Subject Routes
===============
API endpoints for subject catalog & teacher assignment management.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.models.schemas import MessageResponse, SubjectCreate, SubjectUpdate
from backend.services.auth_service import require_role, verify_firebase_token
from backend.services.subject_service import SubjectService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/subjects", tags=["Subjects"])


@router.get("/")
async def get_all_subjects(
    teacher_id: Optional[str] = Query(None, alias="teacherId"),
    user=Depends(verify_firebase_token),
):
    """Get all subjects, optionally filtered by teacherId."""
    subjects = SubjectService.get_all(teacher_id=teacher_id)
    return {"success": True, "subjects": subjects, "total": len(subjects)}


@router.get("/{subject_id}")
async def get_subject(
    subject_id: str,
    user=Depends(verify_firebase_token),
):
    """Get a single subject by ID."""
    subject = SubjectService.get_by_id(subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    return {"success": True, "subject": subject}


@router.post("/")
async def create_subject(
    subject: SubjectCreate,
    user=Depends(require_role("teacher")),
):
    """Create a new subject (admins can assign any professor; teachers create for themselves)."""
    payload = subject.model_dump(by_alias=True)
    if user["role"] != "admin":
        payload["teacherId"] = user.get("registrationNumber") or user["uid"]
    try:
        result = SubjectService.create(payload)
        return {"success": True, "message": "Subject created", "subject": result}
    except ValueError as exc:
        status = 404 if "does not exist" in str(exc) else 409
        raise HTTPException(status_code=status, detail=str(exc))


@router.put("/{subject_id}")
async def update_subject(
    subject_id: str,
    body: SubjectUpdate,
    user=Depends(require_role("admin")),
):
    """Update a subject's name or assigned teacher (admin only)."""
    try:
        result = SubjectService.update(subject_id, body.model_dump(by_alias=True, exclude_none=True))
        return {"success": True, "message": "Subject updated", "subject": result}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{subject_id}")
async def delete_subject(
    subject_id: str,
    user=Depends(require_role("admin")),
):
    """Delete a subject (admin only)."""
    try:
        SubjectService.delete(subject_id)
        return MessageResponse(message=f"Subject {subject_id} deleted")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
