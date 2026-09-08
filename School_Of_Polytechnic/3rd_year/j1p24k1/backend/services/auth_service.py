"""
Authentication Service
=======================
Verifies tokens and resolves user roles from Firestore or LocalStore.
Supports dynamic multi-role login (admin, professor, student).
"""

import logging
from typing import Optional, Dict
from fastapi import HTTPException, Depends, Request
from firebase_admin import auth as firebase_auth

from backend.firebase.firebase_init import get_firestore, get_auth
from backend.services.local_store import local_store

logger = logging.getLogger(__name__)


async def verify_firebase_token(request: Request) -> Dict:
    """
    FastAPI dependency that verifies token from Authorization header
    and returns decoded user info with role.
    """
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
        )

    token = auth_header.split("Bearer ")[1].strip()

    # Support local/demo tokens
    if token.startswith("demo-") or token.startswith("local-"):
        parts = token.split("-")
        if "admin" in token:
            return {
                "uid": "admin",
                "email": "admin@school.com",
                "name": "System Administrator",
                "role": "admin",
            }
        elif "teacher" in token or "prof" in token:
            prof_id = parts[-1] if len(parts) > 2 else "12345"
            prof = local_store.get_professor(prof_id)
            name = prof.get("name", f"Prof. {prof_id}") if prof else f"Prof. {prof_id}"
            return {
                "uid": prof_id,
                "email": f"{prof_id}@faculty.school.com",
                "name": name,
                "role": "teacher",
            }
        else:
            reg_no = parts[-1] if len(parts) > 2 else "12401883"
            student = local_store.get_student(reg_no)
            name = student.get("name", f"Student {reg_no}") if student else f"Student {reg_no}"
            return {
                "uid": f"student_{reg_no}",
                "registrationNumber": reg_no,
                "email": f"{reg_no}@school.com",
                "name": name,
                "role": "student",
            }

    try:
        # Verify the Firebase ID token
        decoded_token = get_auth().verify_id_token(token)
        uid = decoded_token["uid"]
        email = decoded_token.get("email", "")

        # Fetch user role from Firestore 'users' collection
        db = get_firestore()
        user_doc = db.collection("users").document(uid).get()

        if user_doc.exists:
            user_data = user_doc.to_dict()
            role = user_data.get("role", "student")
            name = user_data.get("name", email.split("@")[0])
        else:
            role = "student"
            name = email.split("@")[0]

        return {
            "uid": uid,
            "email": email,
            "name": name,
            "role": role,
        }

    except firebase_auth.InvalidIdTokenError:
        raise HTTPException(status_code=401, detail="Invalid Firebase ID token")
    except firebase_auth.ExpiredIdTokenError:
        raise HTTPException(status_code=401, detail="Firebase ID token has expired")
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")


def require_role(required_role: str):
    """Factory for a FastAPI dependency that enforces a specific role or admin."""
    async def role_checker(user: Dict = Depends(verify_firebase_token)) -> Dict:
        # Admin can access teacher/student endpoints as well
        if user["role"] == "admin" or user["role"] == required_role:
            return user
        raise HTTPException(
            status_code=403,
            detail=f"Access denied. Required role: {required_role}, your role: {user['role']}",
        )

    return role_checker


async def authenticate_dynamic(user_id: str, password: str) -> Dict:
    """
    Authenticate user dynamically by ID and password.
    Validates rules:
    - admin: admin
    - professor: 5-digit registrationNumber
    - student: 7-digit registrationNumber
    """
    cleaned_id = user_id.strip()
    cleaned_pwd = password.strip()

    if not cleaned_id:
        raise HTTPException(status_code=400, detail="Registration Number / ID is required")
    if not cleaned_pwd:
        raise HTTPException(status_code=400, detail="Password is required")

    # Check via LocalStore
    user = local_store.verify_credentials(cleaned_id, cleaned_pwd)
    if not user:
        # Check if ID length was invalid
        if cleaned_id.lower() != "admin" and len(cleaned_id) not in (5, 7):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid ID format. Student ID must be 7 digits, Professor ID must be 5 digits (got {len(cleaned_id)} digits).",
            )
        raise HTTPException(status_code=401, detail="Invalid ID or Password.")

    role = user["role"]
    token = f"local-{role}-{cleaned_id}"
    return {
        "uid": user.get("uid", cleaned_id),
        "email": user.get("email", f"{cleaned_id}@school.com"),
        "name": user.get("name", cleaned_id),
        "role": role,
        "token": token,
        "registrationNumber": user.get("registrationNumber", cleaned_id),
    }


async def login_with_token(id_token: str) -> Dict:
    """Verify legacy or Firebase token."""
    if id_token.startswith("demo-") or id_token.startswith("local-"):
        parts = id_token.split("-")
        if "admin" in id_token:
            return {
                "uid": "admin",
                "email": "admin@school.com",
                "name": "System Administrator",
                "role": "admin",
                "token": id_token,
            }
        elif "teacher" in id_token:
            prof_id = parts[-1] if len(parts) > 2 else "12345"
            prof = local_store.get_professor(prof_id)
            prof_name = prof.get("name", f"Prof. {prof_id}") if prof else f"Prof. {prof_id}"
            return {
                "uid": prof_id,
                "email": f"{prof_id}@faculty.school.com",
                "name": prof_name,
                "role": "teacher",
                "token": id_token,
            }
        else:
            reg_no = parts[-1] if len(parts) > 2 else "12401883"
            student = local_store.get_student(reg_no)
            name = student.get("name", f"Student {reg_no}") if student else f"Student {reg_no}"
            return {
                "uid": f"student_{reg_no}",
                "registrationNumber": reg_no,
                "email": f"{reg_no}@school.com",
                "name": name,
                "role": "student",
                "token": id_token,
            }

    try:
        decoded_token = get_auth().verify_id_token(id_token)
        uid = decoded_token["uid"]
        email = decoded_token.get("email", "")

        db = get_firestore()
        user_doc = db.collection("users").document(uid).get()

        if user_doc.exists:
            user_data = user_doc.to_dict()
            role = user_data.get("role", "student")
            name = user_data.get("name", "")
        else:
            role = "student"
            name = email.split("@")[0]

        return {
            "uid": uid,
            "email": email,
            "name": name,
            "role": role,
            "token": id_token,
        }

    except Exception as e:
        logger.error(f"Login verification failed: {e}")
        raise HTTPException(status_code=401, detail=f"Login failed: {str(e)}")
