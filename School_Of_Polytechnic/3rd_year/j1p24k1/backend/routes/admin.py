"""
Admin Routes
=============
Endpoints for Admin to register students (with photos and face embedding training),
register professors, manage users, and view directory.
"""

import os
import csv
import shutil
import logging
from pathlib import Path
from typing import List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form

from backend.config import settings
from backend.services.auth_service import require_role
from backend.services.local_store import local_store
from backend.services.attendance_service import attendance_service
from recognition.embedding_generator import EmbeddingGenerator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/users")
async def get_all_users():
    """
    Get all registered students and professors with photo and embedding statistics.
    """
    try:
        raw_students = local_store.get_all_students()
        dataset_dir = Path(settings.DATASET_DIR)
        embeddings_dir = Path(settings.EMBEDDINGS_DIR)

        students = []
        for s in raw_students:
            reg = s.get("registrationNumber")
            student_folder = dataset_dir / str(reg)
            photo_count = (
                len([f for f in student_folder.iterdir() if f.is_file()])
                if student_folder.exists()
                else 0
            )
            emb_file = embeddings_dir / f"{reg}.npy"
            has_embedding = emb_file.exists()

            students.append({
                **s,
                "photoCount": photo_count,
                "hasEmbedding": has_embedding,
            })

        professors = local_store.get_all_professors()

        return {
            "success": True,
            "students": students,
            "professors": professors,
            "totalStudents": len(students),
            "totalProfessors": len(professors),
        }
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add-student")
async def add_student(
    name: str = Form(...),
    registrationNumber: str = Form(...),
    password: str = Form(...),
    branch: str = Form(default="IoT & Automation"),
    semester: str = Form(default="5th"),
    photos: List[UploadFile] = File(default=[]),
):
    """
    Register a new student:
    - Enforces length of registrationNumber == 7.
    - Saves uploaded face photos to dataset/<registrationNumber>/.
    - Trains face embeddings model (InsightFace) for student.
    - Hot-reloads embeddings into FaceRecognizer.
    - Saves student profile.
    """
    reg_clean = str(registrationNumber).strip()
    name_clean = str(name).strip()
    pwd_clean = str(password).strip()

    # 1. Validation: length must be 7 or 8 digits
    if len(reg_clean) not in [7, 8]:
        raise HTTPException(
            status_code=400,
            detail=f"Student Registration Number must be 7 or 8 digits/characters (got {len(reg_clean)}).",
        )

    if not name_clean:
        raise HTTPException(status_code=400, detail="Student name cannot be empty.")
    if not pwd_clean:
        raise HTTPException(status_code=400, detail="Password cannot be empty.")

    # Check if student already exists
    existing = local_store.get_student(reg_clean)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Student with Registration Number {reg_clean} already exists.",
        )

    # 2. Save uploaded photos
    dataset_dir = Path(settings.DATASET_DIR)
    student_dir = dataset_dir / reg_clean
    student_dir.mkdir(parents=True, exist_ok=True)

    saved_count = 0
    for idx, photo in enumerate(photos, start=1):
        if photo.filename:
            ext = Path(photo.filename).suffix.lower()
            if not ext:
                ext = ".jpg"
            dest_file = student_dir / f"{idx}{ext}"
            contents = await photo.read()
            with open(dest_file, "wb") as f:
                f.write(contents)
            saved_count += 1

    # 3. Train embeddings if photos provided
    embeddings_dir = Path(settings.EMBEDDINGS_DIR)
    embeddings_dir.mkdir(parents=True, exist_ok=True)
    has_embedding = False
    training_message = "No photos uploaded; face embedding not trained yet."

    if saved_count > 0:
        face_engine = attendance_service.face_engine
        if face_engine and face_engine.is_ready:
            try:
                generator = EmbeddingGenerator(
                    dataset_dir=settings.DATASET_DIR,
                    embeddings_dir=settings.EMBEDDINGS_DIR,
                    face_engine=face_engine,
                    force_regenerate=True,
                )
                embedding = generator.generate_embedding_for_student(student_dir)
                if embedding is not None:
                    emb_path = embeddings_dir / f"{reg_clean}.npy"
                    np.save(str(emb_path), embedding)
                    has_embedding = True

                    # Hot-reload into recognizer
                    if attendance_service.recognizer:
                        attendance_service.recognizer.reload_embeddings()
                    training_message = f"Successfully trained face embedding from {saved_count} photos."
                else:
                    training_message = f"Saved {saved_count} photos, but face engine could not detect clear faces to generate embedding."
            except Exception as e:
                logger.error(f"Error generating embedding for {reg_clean}: {e}")
                training_message = f"Saved {saved_count} photos, but embedding generation error occurred: {str(e)}"
        else:
            training_message = f"Saved {saved_count} photos. Face engine not ready for instant training."

    # 4. Save student record in LocalStore
    student_data = {
        "uid": f"student_{reg_clean}",
        "registrationNumber": reg_clean,
        "name": name_clean,
        "password": pwd_clean,
        "branch": branch.strip() or "IoT & Automation",
        "semester": semester.strip() or "5th",
        "email": f"{reg_clean}@school.com",
        "role": "student",
        "hasEmbedding": has_embedding,
        "photoCount": saved_count,
    }

    local_store.add_student(student_data)

    # Automatically synchronize with students.csv
    try:
        csv_file = Path("c:/Users/aman1/Desktop/IoT/students.csv")
        rows = []
        if csv_file.exists() and csv_file.stat().st_size > 0:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [r for r in reader if r.get("registrationNumber") != reg_clean]
        rows.append({
            "registrationNumber": reg_clean,
            "name": name_clean,
            "password": pwd_clean,
            "branch": student_data["branch"],
            "semester": student_data["semester"],
        })
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["registrationNumber", "name", "password", "branch", "semester"])
            writer.writeheader()
            writer.writerows(rows)
    except Exception as e:
        logger.warning(f"Could not update students.csv: {e}")

    return {
        "success": True,
        "message": f"Student {reg_clean} added successfully! {training_message}",
        "student": student_data,
        "trained": has_embedding,
        "photoCount": saved_count,
    }


@router.post("/add-professor")
async def add_professor(
    name: str = Form(...),
    registrationNumber: str = Form(...),
    password: str = Form(...),
    department: str = Form(default="IoT & Computer Science"),
):
    """
    Register a new professor / faculty member:
    - Enforces length of registrationNumber == 5.
    - Saves professor profile and credentials.
    """
    reg_clean = str(registrationNumber).strip()
    name_clean = str(name).strip()
    pwd_clean = str(password).strip()

    # 1. Validation: length must be exactly 5
    if len(reg_clean) != 5:
        raise HTTPException(
            status_code=400,
            detail=f"Professor ID must be exactly 5 digits/characters (got {len(reg_clean)}).",
        )

    if not name_clean:
        raise HTTPException(status_code=400, detail="Professor name cannot be empty.")
    if not pwd_clean:
        raise HTTPException(status_code=400, detail="Password cannot be empty.")

    existing = local_store.get_professor(reg_clean)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Professor with ID {reg_clean} already exists.",
        )

    prof_data = {
        "uid": reg_clean,
        "registrationNumber": reg_clean,
        "name": name_clean,
        "password": pwd_clean,
        "department": department.strip() or "IoT & Computer Science",
        "email": f"{reg_clean}@faculty.school.com",
        "role": "teacher",
        "assignedClasses": 20,
        "completedClasses": 0,
    }

    local_store.add_professor(prof_data)

    # Automatically synchronize with teacher.csv
    try:
        csv_file = Path("c:/Users/aman1/Desktop/IoT/teacher.csv")
        rows = []
        if csv_file.exists() and csv_file.stat().st_size > 0:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [r for r in reader if r.get("registrationNumber") != reg_clean]
        rows.append({
            "registrationNumber": reg_clean,
            "name": name_clean,
            "password": pwd_clean,
            "department": prof_data["department"],
            "assignedClasses": 20,
            "completedClasses": 0,
        })
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["registrationNumber", "name", "password", "department", "assignedClasses", "completedClasses"])
            writer.writeheader()
            writer.writerows(rows)
    except Exception as e:
        logger.warning(f"Could not update teacher.csv: {e}")

    return {
        "success": True,
        "message": f"Professor {name_clean} (ID: {reg_clean}) added successfully!",
        "professor": prof_data,
    }


@router.delete("/student/{reg_no}")
async def delete_student(reg_no: str):
    """Delete a student and their face dataset & embedding."""
    reg_clean = reg_no.strip()
    deleted = local_store.delete_student(reg_clean)

    # Delete from students.csv
    try:
        csv_file = Path("c:/Users/aman1/Desktop/IoT/students.csv")
        if csv_file.exists() and csv_file.stat().st_size > 0:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [r for r in reader if r.get("registrationNumber") != reg_clean]
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["registrationNumber", "name", "password", "branch", "semester"])
                writer.writeheader()
                writer.writerows(rows)
    except Exception as e:
        logger.warning(f"Could not remove from students.csv: {e}")

    # Delete dataset directory
    student_dir = Path(settings.DATASET_DIR) / reg_clean
    if student_dir.exists():
        shutil.rmtree(student_dir, ignore_errors=True)

    # Delete embedding file
    emb_file = Path(settings.EMBEDDINGS_DIR) / f"{reg_clean}.npy"
    if emb_file.exists():
        emb_file.unlink(missing_ok=True)
        if attendance_service.recognizer:
            attendance_service.recognizer.reload_embeddings()

    return {"success": True, "message": f"Student {reg_clean} deleted successfully."}


@router.delete("/professor/{reg_no}")
async def delete_professor(reg_no: str):
    """Delete a professor."""
    reg_clean = reg_no.strip()
    deleted = local_store.delete_professor(reg_clean)

    # Delete from teacher.csv
    try:
        csv_file = Path("c:/Users/aman1/Desktop/IoT/teacher.csv")
        if csv_file.exists() and csv_file.stat().st_size > 0:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                rows = [r for r in reader if r.get("registrationNumber") != reg_clean]
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["registrationNumber", "name", "password", "department", "assignedClasses", "completedClasses"])
                writer.writeheader()
                writer.writerows(rows)
    except Exception as e:
        logger.warning(f"Could not remove from teacher.csv: {e}")

    return {"success": True, "message": f"Professor {reg_clean} deleted successfully."}


@router.post("/sync-csv")
async def sync_csv_roster():
    """Sync users from external students.csv and teacher.csv."""
    result = local_store.sync_from_csv()
    return {
        "success": True,
        "message": f"Successfully synced {result['syncedStudents']} students and {result['syncedTeachers']} professors from CSV files.",
        **result,
    }
