"""
Subject Service
================
CRUD operations for subjects backed by the unified DataRepository.
"""

import logging
from typing import Dict, List, Optional

from backend.services.repository import repo
from backend.utils.security import validate_subject_id

logger = logging.getLogger(__name__)


class SubjectService:
    """Handles subject data operations uniformly across Firestore or LocalStore."""

    @staticmethod
    def get_all(teacher_id: Optional[str] = None) -> List[Dict]:
        return repo.get_all_subjects(teacher_id=teacher_id)

    @staticmethod
    def get_by_id(subject_id: str) -> Optional[Dict]:
        sid = validate_subject_id(subject_id)
        return repo.get_subject(sid)

    @staticmethod
    def create(subject_data: Dict) -> Dict:
        sid = validate_subject_id(subject_data.get("subjectId", ""))
        if repo.get_subject(sid):
            raise ValueError(f"Subject {sid} already exists")

        teacher_id = str(subject_data.get("teacherId", "")).strip()
        if not teacher_id:
            raise ValueError("teacherId is required")

        # Validate professor exists (unless admin assigns custom ID)
        if not repo.get_professor(teacher_id):
            raise ValueError(f"Professor with ID '{teacher_id}' does not exist")

        return repo.upsert_subject({
            "subjectId": sid,
            "subjectName": str(subject_data.get("subjectName", "")).strip(),
            "teacherId": teacher_id,
            "code": sid,
        })

    @staticmethod
    def update(subject_id: str, update_data: Dict) -> Dict:
        sid = validate_subject_id(subject_id)
        existing = repo.get_subject(sid)
        if not existing:
            raise ValueError(f"Subject {sid} not found")

        teacher_id = update_data.get("teacherId")
        if teacher_id is not None:
            teacher_id = str(teacher_id).strip()
            if not repo.get_professor(teacher_id):
                raise ValueError(f"Professor with ID '{teacher_id}' does not exist")

        merged = {
            "subjectId": sid,
            "subjectName": update_data.get("subjectName") or existing["subjectName"],
            "teacherId": teacher_id if teacher_id is not None else existing["teacherId"],
            "code": sid,
        }
        return repo.upsert_subject(merged)

    @staticmethod
    def delete(subject_id: str) -> bool:
        sid = validate_subject_id(subject_id)
        if not repo.delete_subject(sid):
            raise ValueError(f"Subject {sid} not found")
        return True
