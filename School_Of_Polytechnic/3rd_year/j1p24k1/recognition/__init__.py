"""
Smart Attendance System - Recognition Engine
=============================================
AI-powered face recognition module using InsightFace.

Components:
- camera: USB webcam interface (local server mode only; cloud uses browser frames)
- face_engine: InsightFace face detection and embedding extraction
- embedding_generator: Dataset scanning and .npy embedding generation
- recognizer: Face embedding comparison and student identification
- session_manager: Attendance session lifecycle and duplicate prevention
"""

from .camera import CameraSource
from .face_engine import FaceEngine
from .embedding_generator import EmbeddingGenerator
from .recognizer import FaceRecognizer
from .session_manager import SessionManager

__all__ = [
    "CameraSource",
    "FaceEngine",
    "EmbeddingGenerator",
    "FaceRecognizer",
    "SessionManager",
]
