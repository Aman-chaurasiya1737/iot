"""
Subject Service
================
CRUD operations for the 'subjects' Firestore collection.
"""

import logging
from typing import Dict, List, Optional

from backend.firebase.firebase_init import get_firestore

logger = logging.getLogger(__name__)


class SubjectService:
    """Handles subject data operations in Firestore."""

    COLLECTION = "subjects"

    @staticmethod
    def get_all(teacher_id: Optional[str] = None) -> List[Dict]:
        """
        Get all subjects, optionally filtered by teacher.

        Args:
            teacher_id: Optional teacher ID to filter by.

        Returns:
            List of subject dictionaries.
        """
        try:
            db = get_firestore()
            query = db.collection(SubjectService.COLLECTION)

            if teacher_id:
                query = query.where("teacherId", "==", teacher_id)

            docs = query.stream()
            subjects = []

            for doc in docs:
                data = doc.to_dict()
                data["subjectId"] = doc.id
                subjects.append(data)

            logger.info(f"Retrieved {len(subjects)} subjects")
            return subjects

        except Exception as e:
            logger.warning(f"Firestore unavailable for get_all subjects ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_all_subjects(teacher_id)

    @staticmethod
    def get_by_id(subject_id: str) -> Optional[Dict]:
        """
        Get a single subject by ID.

        Args:
            subject_id: Subject document ID.

        Returns:
            Subject dict or None if not found.
        """
        try:
            db = get_firestore()
            doc = db.collection(SubjectService.COLLECTION).document(subject_id).get()

            if doc.exists:
                data = doc.to_dict()
                data["subjectId"] = doc.id
                return data

            return None

        except Exception as e:
            logger.warning(f"Firestore unavailable for subject {subject_id} ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_subject(subject_id)

    @staticmethod
    def create(subject_data: Dict) -> Dict:
        """
        Create a new subject document.

        Args:
            subject_data: Subject data with 'subjectId', 'subjectName', 'teacherId'.

        Returns:
            Created subject data.
        """
        try:
            db = get_firestore()
            subject_id = subject_data["subjectId"]

            # Check for duplicates
            existing = db.collection(SubjectService.COLLECTION).document(
                subject_id
            ).get()
            if existing.exists:
                raise ValueError(f"Subject {subject_id} already exists")

            doc_data = {
                "subjectName": subject_data.get("subjectName", ""),
                "teacherId": subject_data.get("teacherId", ""),
            }

            db.collection(SubjectService.COLLECTION).document(subject_id).set(doc_data)
            logger.info(f"Created subject: {subject_id}")

            doc_data["subjectId"] = subject_id
            return doc_data

        except Exception as e:
            logger.error(f"Error creating subject: {e}")
            raise
