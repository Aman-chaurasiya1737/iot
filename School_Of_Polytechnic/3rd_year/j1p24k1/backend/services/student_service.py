"""
Student Service
================
CRUD operations for the 'students' Firestore collection.
"""

import logging
from typing import Dict, List, Optional
from pathlib import Path

from backend.firebase.firebase_init import get_firestore
from backend.config import settings

logger = logging.getLogger(__name__)


class StudentService:
    """Handles student data operations in Firestore."""

    COLLECTION = "students"

    @staticmethod
    def get_all() -> List[Dict]:
        """
        Get all students from Firestore.

        Returns:
            List of student dictionaries.
        """
        try:
            db = get_firestore()
            docs = db.collection(StudentService.COLLECTION).stream()

            students = []
            embeddings_dir = Path(settings.EMBEDDINGS_DIR)

            for doc in docs:
                data = doc.to_dict()
                data["registrationNumber"] = doc.id
                # Check if embedding exists
                embedding_path = embeddings_dir / f"{doc.id}.npy"
                data["hasEmbedding"] = embedding_path.exists()
                students.append(data)

            logger.info(f"Retrieved {len(students)} students")
            return students

        except Exception as e:
            logger.warning(f"Firestore unavailable for get_all students ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_all_students()

    @staticmethod
    def get_by_id(registration_number: str) -> Optional[Dict]:
        """
        Get a single student by registration number.

        Args:
            registration_number: Student's registration number (document ID).

        Returns:
            Student dict or None if not found.
        """
        try:
            db = get_firestore()
            doc = db.collection(StudentService.COLLECTION).document(
                registration_number
            ).get()

            if doc.exists:
                data = doc.to_dict()
                data["registrationNumber"] = doc.id
                return data

            return None

        except Exception as e:
            logger.warning(f"Firestore unavailable for student {registration_number} ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_student(registration_number)

    @staticmethod
    def create(student_data: Dict) -> Dict:
        """
        Create a new student document.

        Args:
            student_data: Student data with 'registrationNumber' key.

        Returns:
            Created student data.
        """
        try:
            db = get_firestore()
            reg_number = student_data["registrationNumber"]

            # Check for duplicates
            existing = db.collection(StudentService.COLLECTION).document(
                reg_number
            ).get()
            if existing.exists:
                raise ValueError(f"Student {reg_number} already exists")

            # Prepare document data (exclude registrationNumber as it's the doc ID)
            doc_data = {
                "name": student_data.get("name", ""),
                "branch": student_data.get("branch", ""),
                "semester": student_data.get("semester", ""),
                "email": student_data.get("email", ""),
                "photoURL": student_data.get("photoURL", ""),
            }

            db.collection(StudentService.COLLECTION).document(reg_number).set(doc_data)
            logger.info(f"Created student: {reg_number}")

            doc_data["registrationNumber"] = reg_number
            return doc_data

        except Exception as e:
            logger.error(f"Error creating student: {e}")
            raise

    @staticmethod
    def update(registration_number: str, update_data: Dict) -> Dict:
        """
        Update an existing student document.

        Args:
            registration_number: Student's registration number.
            update_data: Fields to update.

        Returns:
            Updated student data.
        """
        try:
            db = get_firestore()
            doc_ref = db.collection(StudentService.COLLECTION).document(
                registration_number
            )

            doc = doc_ref.get()
            if not doc.exists:
                raise ValueError(f"Student {registration_number} not found")

            # Filter out None values
            filtered_data = {k: v for k, v in update_data.items() if v is not None}

            if filtered_data:
                doc_ref.update(filtered_data)
                logger.info(f"Updated student: {registration_number}")

            # Return updated data
            updated_doc = doc_ref.get()
            data = updated_doc.to_dict()
            data["registrationNumber"] = registration_number
            return data

        except Exception as e:
            logger.error(f"Error updating student {registration_number}: {e}")
            raise

    @staticmethod
    def delete(registration_number: str) -> bool:
        """
        Delete a student document.

        Args:
            registration_number: Student's registration number.

        Returns:
            True if deleted successfully.
        """
        try:
            db = get_firestore()
            doc_ref = db.collection(StudentService.COLLECTION).document(
                registration_number
            )

            doc = doc_ref.get()
            if not doc.exists:
                raise ValueError(f"Student {registration_number} not found")

            doc_ref.delete()
            logger.info(f"Deleted student: {registration_number}")
            return True

        except Exception as e:
            logger.error(f"Error deleting student {registration_number}: {e}")
            raise

    @staticmethod
    def get_name_map() -> Dict[str, str]:
        """
        Get a mapping of registration numbers to student names.

        Returns:
            Dict mapping reg_number -> name.
        """
        try:
            db = get_firestore()
            docs = db.collection(StudentService.COLLECTION).stream()
            return {doc.id: doc.to_dict().get("name", doc.id) for doc in docs}
        except Exception as e:
            logger.warning(f"Firestore unavailable for student name map ({e}). Using local_store.")
            from backend.services.local_store import local_store
            students = local_store.get_all_students()
            return {s["registrationNumber"]: s.get("name", s["registrationNumber"]) for s in students}
