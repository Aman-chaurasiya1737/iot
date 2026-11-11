"""
Smart Attendance System — Backend Configuration
=================================================
Centralized configuration using Pydantic Settings.
All values can be overridden via environment variables or .env file.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings

# Project root directory (parent of backend/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ── Application ──────────────────────────────────────────
    APP_NAME: str = "Smart Attendance System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── Firebase ─────────────────────────────────────────────
    FIREBASE_CREDENTIALS_PATH: str = str(PROJECT_ROOT / "serviceAccountKey.json")
    FIREBASE_STORAGE_BUCKET: str = "smart-attendance-system-fd24c.firebasestorage.app"

    # ── Camera ───────────────────────────────────────────────
    # 'browser' = frames come from browser getUserMedia via WebSocket (cloud-safe)
    # 'server'  = open physical webcam on the server (local only, not for cloud)
    CAMERA_MODE: str = "browser"
    CAMERA_SOURCE: int = 0  # Webcam index (used only in server mode)

    # ── Face Recognition ─────────────────────────────────────
    DATASET_DIR: str = str(PROJECT_ROOT / "dataset")
    EMBEDDINGS_DIR: str = str(PROJECT_ROOT / "embeddings")
    SIMILARITY_THRESHOLD: float = 0.5
    INSIGHTFACE_MODEL: str = "buffalo_l"
    DET_SIZE: int = 640

    # ── Frontend Static Files ────────────────────────────────
    # Path to the built frontend dist directory (served by backend in production)
    FRONTEND_DIST_DIR: str = str(PROJECT_ROOT / "frontend" / "dist")

    # ── Attendance Session ───────────────────────────────────
    SESSION_DURATION_MINUTES: int = 5

    # ── Logging ──────────────────────────────────────────────
    LOG_DIR: str = str(PROJECT_ROOT / "logs")
    LOG_LEVEL: str = "INFO"

    # ── CORS ─────────────────────────────────────────────────
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def camera_source_parsed(self) -> int:
        """Return webcam index (always an integer)."""
        return int(self.CAMERA_SOURCE)

    @property
    def cors_origins_list(self) -> list:
        """Parse CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = str(BACKEND_DIR / ".env")
        env_file_encoding = "utf-8"
        case_sensitive = True


# Global settings instance
settings = Settings()
