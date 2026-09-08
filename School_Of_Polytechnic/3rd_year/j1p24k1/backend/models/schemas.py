"""
Pydantic Schemas
=================
Request and response models for all API endpoints.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ── Authentication ───────────────────────────────────────────

class LoginRequest(BaseModel):
    """Firebase ID token login request."""
    id_token: str = Field(..., description="Firebase ID token from client-side auth")


class LoginResponse(BaseModel):
    """Login response with user details and role."""
    uid: str
    email: str
    name: str
    role: str  # "admin", "teacher", or "student"
    token: str
    registration_number: Optional[str] = Field(default=None, alias="registrationNumber")

    class Config:
        populate_by_name = True


class DynamicLoginRequest(BaseModel):
    """Dynamic unified login request."""
    id: str = Field(..., description="Student ID (7 digits), Faculty ID (5 digits), or admin")
    password: str = Field(..., description="User password")


class AdminAddProfessorRequest(BaseModel):
    """Request body for admin adding a professor."""
    name: str = Field(..., min_length=1)
    registration_number: str = Field(..., alias="registrationNumber", min_length=5, max_length=5)
    password: str = Field(..., min_length=1)
    department: Optional[str] = Field(default="IoT & Computer Science")

    class Config:
        populate_by_name = True


class UserProfile(BaseModel):
    """User profile from Firestore."""
    uid: str
    email: str
    name: str
    role: str
    registration_number: Optional[str] = None  # For students
    teacher_id: Optional[str] = None  # For teachers


# ── Students ─────────────────────────────────────────────────

class StudentCreate(BaseModel):
    """Request body for creating a new student."""
    registration_number: str = Field(..., alias="registrationNumber", min_length=1)
    name: str = Field(..., min_length=1)
    branch: str = Field(default="")
    semester: str = Field(default="")
    email: str = Field(default="")
    photo_url: str = Field(default="", alias="photoURL")

    class Config:
        populate_by_name = True


class StudentUpdate(BaseModel):
    """Request body for updating a student."""
    name: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[str] = None
    email: Optional[str] = None
    photo_url: Optional[str] = Field(default=None, alias="photoURL")

    class Config:
        populate_by_name = True


class StudentResponse(BaseModel):
    """Student response model."""
    registration_number: str = Field(alias="registrationNumber")
    name: str
    branch: str = ""
    semester: str = ""
    email: str = ""
    photo_url: str = Field(default="", alias="photoURL")
    has_embedding: bool = Field(default=False, alias="hasEmbedding")

    class Config:
        populate_by_name = True


# ── Subjects ─────────────────────────────────────────────────

class SubjectCreate(BaseModel):
    """Request body for creating a new subject."""
    subject_id: str = Field(..., alias="subjectId")
    subject_name: str = Field(..., alias="subjectName")
    teacher_id: str = Field(..., alias="teacherId")

    class Config:
        populate_by_name = True


class SubjectResponse(BaseModel):
    """Subject response model."""
    subject_id: str = Field(alias="subjectId")
    subject_name: str = Field(alias="subjectName")
    teacher_id: str = Field(alias="teacherId")

    class Config:
        populate_by_name = True


# ── Attendance ───────────────────────────────────────────────

class AttendanceStartRequest(BaseModel):
    """Request body to start an attendance session."""
    subject_id: str = Field(..., alias="subjectId")

    class Config:
        populate_by_name = True


class AttendanceStopRequest(BaseModel):
    """Request body to stop an attendance session."""
    pass


class AttendanceSessionResponse(BaseModel):
    """Response for an attendance session."""
    session_id: str = Field(alias="sessionId")
    subject_id: str = Field(alias="subjectId")
    teacher_id: str = Field(alias="teacherId")
    start_time: str = Field(alias="startTime")
    end_time: str = Field(alias="endTime")
    status: str
    time_remaining: float = Field(alias="timeRemaining")
    marked_count: int = Field(alias="markedCount")

    class Config:
        populate_by_name = True


class AttendanceRecord(BaseModel):
    """Single attendance record."""
    student_id: str = Field(alias="studentId")
    student_name: str = Field(default="", alias="studentName")
    subject_id: str = Field(alias="subjectId")
    date: str
    time: str
    status: str = "present"
    confidence: float = 0.0
    session_id: str = Field(default="", alias="sessionId")

    class Config:
        populate_by_name = True


class AttendanceHistoryResponse(BaseModel):
    """Response containing attendance history records."""
    records: List[AttendanceRecord]
    total: int


class RecognizedStudentWS(BaseModel):
    """WebSocket message for a recognized student."""
    registration_number: str = Field(alias="registrationNumber")
    name: str
    confidence: float
    time: str
    is_new: bool = Field(alias="isNew")

    class Config:
        populate_by_name = True


# ── General ──────────────────────────────────────────────────

class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response model."""
    detail: str
    success: bool = False
