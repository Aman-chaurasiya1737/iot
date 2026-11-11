"""
Smart Attendance System — FastAPI Application
===============================================
Main entry point for the backend server.

Initializes:
- Firebase Admin SDK
- Face recognition engine & embeddings
- REST API routes
- WebSocket endpoint for live attendance streaming

Run with:
    cd backend
    uvicorn main:app --reload
"""

import sys
import os
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Add project root to Python path so 'recognition' package is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings
from backend.firebase.firebase_init import initialize_firebase
from backend.routes import auth, attendance, students, subjects, admin
from backend.services.attendance_service import attendance_service
from recognition.face_engine import FaceEngine
from recognition.embedding_generator import EmbeddingGenerator
from recognition.recognizer import FaceRecognizer

# ── Logging Setup ────────────────────────────────────────────

log_dir = Path(settings.LOG_DIR)
log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / "app.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ── Global AI Components ─────────────────────────────────────
face_engine = FaceEngine(
    model_name=settings.INSIGHTFACE_MODEL,
    det_size=(settings.DET_SIZE, settings.DET_SIZE),
)
recognizer = FaceRecognizer(
    embeddings_dir=settings.EMBEDDINGS_DIR,
    similarity_threshold=settings.SIMILARITY_THRESHOLD,
)


# ── Application Lifecycle ────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info("=" * 60)
    logger.info(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 60)

    # 1. Initialize Firebase
    logger.info("Initializing Firebase...")
    try:
        initialize_firebase()
    except Exception as e:
        logger.error(f"Firebase initialization failed: {e}")
        logger.warning("Server will start without Firebase. Some features may not work.")

    # 2. Initialize Face Engine
    logger.info("Initializing Face Recognition Engine...")
    if face_engine.initialize():
        logger.info("Face engine ready")
    else:
        logger.error("Face engine initialization failed!")

    # 3. Generate Embeddings
    logger.info("Scanning dataset for embeddings...")
    generator = EmbeddingGenerator(
        dataset_dir=settings.DATASET_DIR,
        embeddings_dir=settings.EMBEDDINGS_DIR,
        face_engine=face_engine,
    )
    generator.generate_all()

    # 4. Load Embeddings into Recognizer
    count = recognizer.load_embeddings()
    logger.info(f"Recognizer loaded with {count} student embeddings")

    # 5. Initialize Attendance Service
    attendance_service.initialize(face_engine, recognizer)

    logger.info("=" * 60)
    logger.info("  Server ready!")
    logger.info("=" * 60)

    yield  # Application runs

    # Shutdown
    logger.info("Shutting down...")
    if attendance_service.session_manager.is_session_active():
        attendance_service.stop_session()


# ── FastAPI Application ──────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered Smart Attendance System using face recognition",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(attendance.router)
app.include_router(students.router)
app.include_router(subjects.router)
app.include_router(admin.router)


# ── WebSocket Endpoint ───────────────────────────────────────

@app.websocket("/ws/attendance")
async def websocket_attendance(websocket: WebSocket):
    """
    WebSocket endpoint for live attendance streaming.

    In browser camera mode (CAMERA_MODE=browser):
      - Receives binary JPEG frames from the browser's getUserMedia().
      - Runs face recognition on each frame.
      - Broadcasts annotated frame + recognition results back to all clients.

    In server camera mode (CAMERA_MODE=server):
      - Receives text ping/control messages only.
      - Frame broadcasting is done by the background recognition loop.
    """
    await websocket.accept()
    attendance_service.register_ws_client(websocket)
    logger.info("WebSocket client connected for attendance streaming")

    try:
        while True:
            # Receive either binary frame data or text control messages
            message = await websocket.receive()

            if message["type"] == "websocket.receive":
                if message.get("bytes"):  # Binary frame from browser camera
                    await attendance_service.process_browser_frame(message["bytes"])
                elif message.get("text"):  # Text control message
                    logger.debug(f"WebSocket control: {message['text']}")

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        attendance_service.unregister_ws_client(websocket)


# ── Health Check ─────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "camera_mode": settings.CAMERA_MODE,
        "face_engine_ready": face_engine.is_ready,
        "embeddings_loaded": recognizer.student_count,
        "session_active": attendance_service.session_manager.is_session_active(),
    }


@app.get("/")
async def root():
    """Root endpoint — serves frontend in production, or API info in dev."""
    dist_dir = Path(settings.FRONTEND_DIST_DIR)
    index_html = dist_dir / "index.html"
    if index_html.exists():
        return FileResponse(str(index_html))
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "camera_mode": settings.CAMERA_MODE,
        "docs": "/docs",
    }


# ── Serve built frontend static files ───────────────────────
# Mount AFTER all API routes so they don't shadow /api/* endpoints
_dist_dir = Path(settings.FRONTEND_DIST_DIR)
if _dist_dir.exists():
    # Serve JS/CSS/assets
    app.mount("/assets", StaticFiles(directory=str(_dist_dir / "assets")), name="assets")
    logger.info(f"Serving frontend static files from: {_dist_dir}")

    # SPA fallback — any unknown path returns index.html for client-side routing
    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        """Serve React SPA for all non-API routes."""
        index_html = _dist_dir / "index.html"
        if index_html.exists():
            return FileResponse(str(index_html))
        return {"detail": "Frontend not built yet"}
