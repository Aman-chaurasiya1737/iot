"""
Attendance Service
===================
Core business logic for the attendance system:
- Start/stop attendance sessions
- Run the face recognition loop in a background thread
- Stream results via WebSocket
- Save attendance records to Firestore
"""

import asyncio
import base64
import cv2
import json
import logging
import threading
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Set

import numpy as np

from backend.config import settings
from backend.firebase.firebase_init import get_firestore
from backend.services.student_service import StudentService
from recognition.face_engine import FaceEngine
from recognition.recognizer import FaceRecognizer
from recognition.session_manager import SessionManager, SessionStatus

# Only import CameraSource when server mode is active
if settings.CAMERA_MODE == "server":
    from recognition.camera import CameraSource

logger = logging.getLogger(__name__)


class AttendanceService:
    """
    Manages the complete attendance workflow:
    1. Initialize camera and AI engine
    2. Start/stop recognition sessions
    3. Process frames and identify students
    4. Save attendance to Firestore
    5. Stream results to connected WebSocket clients
    """

    def __init__(self):
        self.camera: Optional[CameraSource] = None
        self.face_engine: Optional[FaceEngine] = None
        self.recognizer: Optional[FaceRecognizer] = None
        self.session_manager = SessionManager(
            duration_minutes=settings.SESSION_DURATION_MINUTES
        )

        # WebSocket connections for live streaming
        self._ws_clients: Set = set()
        self._recognition_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Student name lookup cache
        self._student_names: Dict[str, str] = {}

        # Event loop reference for async operations from thread
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def initialize(self, face_engine: FaceEngine, recognizer: FaceRecognizer) -> None:
        """
        Set up the face engine and recognizer references.

        Args:
            face_engine: Initialized FaceEngine instance.
            recognizer: Initialized FaceRecognizer instance.
        """
        self.face_engine = face_engine
        self.recognizer = recognizer

        # Set session end callback
        self.session_manager.set_on_session_end(self._on_session_end)

        logger.info(
            f"AttendanceService initialized. Camera mode: {settings.CAMERA_MODE.upper()}"
        )

    def _refresh_student_names(self) -> None:
        """Refresh the student name lookup cache from Firestore."""
        try:
            self._student_names = StudentService.get_name_map()
            logger.info(f"Loaded {len(self._student_names)} student names")
        except Exception as e:
            logger.error(f"Failed to load student names: {e}")

    def register_ws_client(self, websocket) -> None:
        """Register a WebSocket client for live updates."""
        self._ws_clients.add(websocket)
        logger.info(f"WebSocket client connected. Total: {len(self._ws_clients)}")

    def unregister_ws_client(self, websocket) -> None:
        """Unregister a WebSocket client."""
        self._ws_clients.discard(websocket)
        logger.info(f"WebSocket client disconnected. Total: {len(self._ws_clients)}")

    async def _broadcast_ws(self, message: Dict) -> None:
        """Broadcast a message to all connected WebSocket clients."""
        if not self._ws_clients:
            return

        dead_clients = set()
        data = json.dumps(message)

        for ws in self._ws_clients.copy():
            try:
                await ws.send_text(data)
            except Exception:
                dead_clients.add(ws)

        # Clean up dead connections
        for ws in dead_clients:
            self._ws_clients.discard(ws)

    def _broadcast_from_thread(self, message: Dict) -> None:
        """Broadcast a WebSocket message from a non-async thread."""
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._broadcast_ws(message), self._loop
            )

    def start_session(
        self,
        subject_id: str,
        teacher_id: str,
        event_loop: asyncio.AbstractEventLoop,
    ) -> Dict:
        """
        Start an attendance session.

        Args:
            subject_id: Subject ID for this session.
            teacher_id: Teacher who started the session.
            event_loop: The running async event loop for WebSocket broadcasts.

        Returns:
            Session info dict.

        Raises:
            RuntimeError: If a session is already active or camera fails.
        """
        if self.session_manager.is_session_active():
            raise RuntimeError("An attendance session is already active")

        if not self.face_engine or not self.face_engine.is_ready:
            raise RuntimeError("Face recognition engine is not initialized")

        self._loop = event_loop

        # Refresh student name cache
        self._refresh_student_names()

        # In server mode: open the physical camera and start recognition loop.
        # In browser mode: camera is handled by the browser; frames arrive via WebSocket.
        if settings.CAMERA_MODE == "server":
            self.camera = CameraSource(source=settings.camera_source_parsed)
            if not self.camera.open():
                raise RuntimeError(
                    "Failed to open webcam. Check that a USB camera is connected "
                    "and CAMERA_SOURCE index is correct."
                )
        else:
            logger.info(
                "Browser camera mode — USB webcam will be streamed by the browser."
            )
            self.camera = None

        # Create session
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"

        try:
            session = self.session_manager.start_session(
                session_id=session_id,
                subject_id=subject_id,
                teacher_id=teacher_id,
            )
        except RuntimeError as e:
            if self.camera:
                self.camera.release()
            raise e

        # Save session to Firestore
        self._save_session_to_firestore(session)

        # Start recognition loop only in server mode
        if settings.CAMERA_MODE == "server":
            self._stop_event.clear()
            self._recognition_thread = threading.Thread(
                target=self._recognition_loop,
                daemon=True,
                name="recognition-loop",
            )
            self._recognition_thread.start()

        logger.info(f"Attendance session started: {session_id}")
        return self.session_manager.get_session_info()

    def stop_session(self) -> Optional[Dict]:
        """
        Stop the current attendance session.

        Returns:
            Session results dict, or None if no active session.
        """
        if not self.session_manager.is_session_active():
            return None

        # Signal recognition thread to stop
        self._stop_event.set()

        # Stop the session
        session = self.session_manager.stop_session()

        # Wait for recognition thread to finish
        if self._recognition_thread and self._recognition_thread.is_alive():
            self._recognition_thread.join(timeout=5.0)

        # Release camera
        if self.camera:
            self.camera.release()
            self.camera = None

        # Update session in Firestore
        if session:
            self._update_session_in_firestore(session)

        # Broadcast session end
        self._broadcast_from_thread({
            "type": "session_end",
            "data": self.session_manager.get_session_results(),
        })

        logger.info(f"Attendance session stopped. Marked: {session.marked_count if session else 0}")

        results = {
            "sessionInfo": self.session_manager.get_session_info(),
            "results": self.session_manager.get_session_results(),
        }

        return results

    def _recognition_loop(self) -> None:
        """
        Main recognition loop — runs in a background thread.

        Captures frames, detects faces, identifies students,
        and streams results to WebSocket clients.
        """
        logger.info("Recognition loop started")
        frame_count = 0
        process_every_n = 3  # Process every Nth frame to reduce CPU load

        while not self._stop_event.is_set() and self.session_manager.is_session_active():
            if not self.camera or not self.camera.is_opened():
                logger.error("Camera disconnected during session")
                break

            ret, frame = self.camera.read_frame()
            if not ret or frame is None:
                time.sleep(0.03)
                continue

            frame_count += 1

            # Process every Nth frame
            if frame_count % process_every_n != 0:
                # Still send the frame for live preview (without recognition)
                self._send_frame(frame, [])
                time.sleep(0.03)
                continue

            # Detect and recognize faces
            detected_faces = self.face_engine.detect_faces(frame)
            face_results = []

            for face in detected_faces:
                reg_number, confidence = self.recognizer.identify(face.embedding)
                is_known = reg_number != "UNKNOWN"
                student_name = self._student_names.get(reg_number, reg_number)

                face_info = {
                    "bbox": face.bbox.tolist(),
                    "name": student_name if is_known else "UNKNOWN",
                    "registrationNumber": reg_number,
                    "confidence": confidence,
                    "is_known": is_known,
                }
                face_results.append(face_info)

                # Mark attendance if known and not already marked
                if is_known and not self.session_manager.is_already_marked(reg_number):
                    marked = self.session_manager.mark_student(
                        registration_number=reg_number,
                        name=student_name,
                        confidence=confidence,
                        frame_number=frame_count,
                    )

                    if marked:
                        # Save to Firestore
                        self._save_attendance_record(reg_number, student_name, confidence)

                        # Broadcast new recognition
                        self._broadcast_from_thread({
                            "type": "student_recognized",
                            "data": {
                                "registrationNumber": reg_number,
                                "name": student_name,
                                "confidence": round(confidence, 4),
                                "time": datetime.now().strftime("%H:%M:%S"),
                                "isNew": True,
                            },
                        })

            # Draw annotations and send frame
            annotated_frame = self.face_engine.draw_results(frame, face_results)
            self._send_frame(annotated_frame, face_results)

            # Small delay to control frame rate
            time.sleep(0.05)

        # Session ended — clean up
        logger.info(f"Recognition loop ended. Processed {frame_count} frames.")

        if self.session_manager.is_session_active():
            # Timer expired — auto-stop
            self.stop_session()

    def _send_frame(self, frame, faces: List[Dict]) -> None:
        """Encode frame as JPEG and broadcast via WebSocket."""
        try:
            _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            frame_b64 = base64.b64encode(buffer).decode("utf-8")

            session_info = self.session_manager.get_session_info()

            self._broadcast_from_thread({
                "type": "frame",
                "data": {
                    "frame": frame_b64,
                    "faces": faces,
                    "sessionInfo": session_info,
                },
            })
        except Exception as e:
            logger.debug(f"Frame send error: {e}")

    async def process_browser_frame(self, frame_bytes: bytes) -> None:
        """
        Process a raw JPEG frame sent by the browser over WebSocket.

        Called in browser camera mode when the frontend streams frames
        from the teacher's USB webcam via getUserMedia().

        Args:
            frame_bytes: Raw JPEG bytes from the browser.
        """
        if not self.session_manager.is_session_active():
            return
        if not self.face_engine or not self.face_engine.is_ready:
            return

        try:
            # Decode JPEG bytes → numpy array
            np_arr = np.frombuffer(frame_bytes, dtype=np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            if frame is None:
                return

            # Detect and recognize faces
            detected_faces = self.face_engine.detect_faces(frame)
            face_results = []

            for face in detected_faces:
                reg_number, confidence = self.recognizer.identify(face.embedding)
                is_known = reg_number != "UNKNOWN"
                student_name = self._student_names.get(reg_number, reg_number)

                face_info = {
                    "bbox": face.bbox.tolist(),
                    "name": student_name if is_known else "UNKNOWN",
                    "registrationNumber": reg_number,
                    "confidence": confidence,
                    "is_known": is_known,
                }
                face_results.append(face_info)

                # Mark attendance if known and not already marked
                if is_known and not self.session_manager.is_already_marked(reg_number):
                    marked = self.session_manager.mark_student(
                        registration_number=reg_number,
                        name=student_name,
                        confidence=confidence,
                        frame_number=0,
                    )
                    if marked:
                        self._save_attendance_record(reg_number, student_name, confidence)
                        await self._broadcast_ws({
                            "type": "student_recognized",
                            "data": {
                                "registrationNumber": reg_number,
                                "name": student_name,
                                "confidence": round(confidence, 4),
                                "time": datetime.now().strftime("%H:%M:%S"),
                                "isNew": True,
                            },
                        })

            # Draw annotations and broadcast annotated frame back to browser
            annotated_frame = self.face_engine.draw_results(frame, face_results)
            _, buffer = cv2.imencode(".jpg", annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            frame_b64 = base64.b64encode(buffer).decode("utf-8")

            await self._broadcast_ws({
                "type": "frame",
                "data": {
                    "frame": frame_b64,
                    "faces": face_results,
                    "sessionInfo": self.session_manager.get_session_info(),
                },
            })

        except Exception as e:
            logger.error(f"Browser frame processing error: {e}")


    def _save_session_to_firestore(self, session) -> None:
        """Save a new attendance session document to Firestore and local store."""
        session_data = {
            "sessionId": session.session_id,
            "subjectId": session.subject_id,
            "teacherId": session.teacher_id,
            "startTime": session.start_time.isoformat(),
            "endTime": session.end_time.isoformat(),
            "status": session.status.value,
        }
        # Always save to local store
        try:
            from backend.services.local_store import local_store
            local_store.add_session(session_data)
        except Exception as e:
            logger.error(f"Local store session save error: {e}")

        try:
            db = get_firestore()
            db.collection("attendanceSessions").document(session.session_id).set(session_data)
        except Exception as e:
            logger.warning(f"Firestore unavailable for session save ({e}). Saved locally.")

    def _update_session_in_firestore(self, session) -> None:
        """Update session status in Firestore and local store."""
        updates = {
            "status": session.status.value,
            "markedCount": session.marked_count,
        }
        # Always update local store
        try:
            from backend.services.local_store import local_store
            local_store.update_session(session.session_id, updates)
        except Exception as e:
            logger.error(f"Local store session update error: {e}")

        try:
            db = get_firestore()
            db.collection("attendanceSessions").document(session.session_id).update(updates)
        except Exception as e:
            logger.warning(f"Firestore unavailable for session update ({e}). Updated locally.")

    def _save_attendance_record(
        self, reg_number: str, name: str, confidence: float, subject_id: Optional[str] = None
    ) -> None:
        """Save a single attendance record to Firestore and local store."""
        session = self.session_manager.current_session
        now = datetime.now()
        effective_subject_id = subject_id or (session.subject_id if session else "IOT301")

        record = {
            "studentId": reg_number,
            "studentName": name,
            "subjectId": effective_subject_id,
            "sessionId": session.session_id if session else f"manual_{now.strftime('%Y%m%d_%H%M%S')}",
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "status": "present",
            "confidence": round(confidence, 4),
        }

        # Always save to local store
        try:
            from backend.services.local_store import local_store
            local_store.add_attendance(record)
            logger.info(f"Saved attendance record locally for {reg_number}")
        except Exception as e:
            logger.error(f"Local store attendance save error: {e}")

        try:
            db = get_firestore()
            db.collection("attendance").add(record)
            logger.info(f"Saved attendance record to Firestore: {reg_number}")
        except Exception as e:
            logger.warning(f"Firestore unavailable for record save ({e}). Saved locally.")

    def _on_session_end(self, session) -> None:
        """Callback when session timer expires."""
        logger.info(f"Session ended callback: {session.session_id}")
        self._stop_event.set()

    def get_history(
        self,
        subject_id: Optional[str] = None,
        student_id: Optional[str] = None,
        date: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[Dict]:
        """
        Query attendance history from Firestore.

        Args:
            subject_id: Filter by subject.
            student_id: Filter by student registration number.
            date: Filter by date (YYYY-MM-DD).
            session_id: Filter by session ID.

        Returns:
            List of attendance records.
        """
        try:
            db = get_firestore()
            query = db.collection("attendance")

            if subject_id:
                query = query.where("subjectId", "==", subject_id)
            if student_id:
                query = query.where("studentId", "==", student_id)
            if date:
                query = query.where("date", "==", date)
            if session_id:
                query = query.where("sessionId", "==", session_id)

            docs = query.stream()
            records = []

            for doc in docs:
                data = doc.to_dict()
                data["id"] = doc.id
                records.append(data)

            # Sort by date and time descending
            records.sort(
                key=lambda r: f"{r.get('date', '')} {r.get('time', '')}",
                reverse=True,
            )

            logger.info(f"Retrieved {len(records)} attendance records")
            return records

        except Exception as e:
            logger.warning(f"Firestore unavailable for history ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_attendance(
                subject_id=subject_id,
                student_id=student_id,
                date=date,
                session_id=session_id,
            )

    def get_sessions(
        self,
        teacher_id: Optional[str] = None,
        subject_id: Optional[str] = None,
    ) -> List[Dict]:
        """
        Get attendance sessions from Firestore or local store.

        Args:
            teacher_id: Filter by teacher.
            subject_id: Filter by subject.

        Returns:
            List of session records.
        """
        try:
            db = get_firestore()
            query = db.collection("attendanceSessions")

            if teacher_id:
                query = query.where("teacherId", "==", teacher_id)
            if subject_id:
                query = query.where("subjectId", "==", subject_id)

            docs = query.stream()
            sessions = []

            for doc in docs:
                data = doc.to_dict()
                sessions.append(data)

            sessions.sort(key=lambda s: s.get("startTime", ""), reverse=True)
            return sessions

        except Exception as e:
            logger.warning(f"Firestore unavailable for sessions ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_sessions(teacher_id=teacher_id, subject_id=subject_id)

    def get_student_attendance_stats(self, student_id: str) -> Dict:
        """
        Get attendance statistics for a student from Firestore or local store.

        Args:
            student_id: Student registration number.

        Returns:
            Dict with overall and subject-wise attendance stats.
        """
        try:
            records = self.get_history(student_id=student_id)

            # Group by subject
            subject_stats = {}
            for record in records:
                sid = record.get("subjectId", "unknown")
                if sid not in subject_stats:
                    subject_stats[sid] = {"present": 0, "total": 0}
                subject_stats[sid]["present"] += 1

            # Get total sessions per subject
            db = get_firestore()
            sessions = db.collection("attendanceSessions").stream()
            session_counts = {}
            for session_doc in sessions:
                s_data = session_doc.to_dict()
                sid = s_data.get("subjectId", "unknown")
                if s_data.get("status") in ["completed", "stopped"]:
                    session_counts[sid] = session_counts.get(sid, 0) + 1

            # Calculate percentages
            for sid in subject_stats:
                total = session_counts.get(sid, subject_stats[sid]["present"])
                subject_stats[sid]["total"] = total
                if total > 0:
                    subject_stats[sid]["percentage"] = round(
                        (subject_stats[sid]["present"] / total) * 100, 1
                    )
                else:
                    subject_stats[sid]["percentage"] = 0

            total_present = sum(s["present"] for s in subject_stats.values())
            total_sessions = sum(s["total"] for s in subject_stats.values())
            overall = round((total_present / total_sessions * 100), 1) if total_sessions > 0 else 0

            return {
                "overall": overall,
                "totalPresent": total_present,
                "totalSessions": total_sessions,
                "subjects": subject_stats,
                "recentRecords": records[:20],
            }

        except Exception as e:
            logger.warning(f"Firestore unavailable for stats ({e}). Using local_store.")
            from backend.services.local_store import local_store
            return local_store.get_student_stats(student_id)


# Singleton instance
attendance_service = AttendanceService()
