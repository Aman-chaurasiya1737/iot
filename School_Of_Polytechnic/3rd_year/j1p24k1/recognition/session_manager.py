"""
Session Manager
================
Manages the lifecycle of an attendance session:
- Start/stop session
- 5-minute auto-stop timer
- Duplicate detection prevention (each student marked once)
- Session state tracking
"""

import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class SessionStatus(str, Enum):
    """Attendance session status."""
    IDLE = "idle"
    ACTIVE = "active"
    COMPLETED = "completed"
    STOPPED = "stopped"


@dataclass
class RecognizedStudent:
    """Record of a recognized student during a session."""
    registration_number: str
    name: str
    confidence: float
    recognized_at: datetime
    frame_number: int


@dataclass
class AttendanceSession:
    """Represents a single attendance session."""
    session_id: str
    subject_id: str
    teacher_id: str
    start_time: datetime
    end_time: datetime
    status: SessionStatus = SessionStatus.ACTIVE
    recognized_students: Dict[str, RecognizedStudent] = field(default_factory=dict)

    @property
    def duration_seconds(self) -> float:
        """Total session duration in seconds."""
        return (self.end_time - self.start_time).total_seconds()

    @property
    def time_remaining(self) -> float:
        """Seconds remaining in the session."""
        remaining = (self.end_time - datetime.now()).total_seconds()
        return max(0, remaining)

    @property
    def is_expired(self) -> bool:
        """Check if the session has exceeded its time limit."""
        return datetime.now() >= self.end_time

    @property
    def marked_count(self) -> int:
        """Number of students marked in this session."""
        return len(self.recognized_students)


class SessionManager:
    """
    Manages attendance session lifecycle and duplicate prevention.

    Only one session can be active at a time.
    Sessions automatically expire after the configured duration.
    """

    DEFAULT_DURATION_MINUTES = 5

    def __init__(self, duration_minutes: int = DEFAULT_DURATION_MINUTES):
        """
        Initialize the session manager.

        Args:
            duration_minutes: Session duration in minutes (default: 5).
        """
        self.duration_minutes = duration_minutes
        self._current_session: Optional[AttendanceSession] = None
        self._lock = threading.Lock()
        self._on_session_end_callback = None
        self._timer: Optional[threading.Timer] = None

    @property
    def current_session(self) -> Optional[AttendanceSession]:
        """Get the current active session."""
        return self._current_session

    def start_session(
        self,
        session_id: str,
        subject_id: str,
        teacher_id: str,
    ) -> AttendanceSession:
        """
        Start a new attendance session.

        Args:
            session_id: Unique session identifier.
            subject_id: Subject being taught.
            teacher_id: Teacher starting the session.

        Returns:
            The created AttendanceSession.

        Raises:
            RuntimeError: If a session is already active.
        """
        with self._lock:
            if self._current_session and self._current_session.status == SessionStatus.ACTIVE:
                if not self._current_session.is_expired:
                    raise RuntimeError(
                        f"Session already active: {self._current_session.session_id}"
                    )
                # Auto-complete expired session
                self._complete_current_session()

            now = datetime.now()
            end_time = now + timedelta(minutes=self.duration_minutes)

            self._current_session = AttendanceSession(
                session_id=session_id,
                subject_id=subject_id,
                teacher_id=teacher_id,
                start_time=now,
                end_time=end_time,
                status=SessionStatus.ACTIVE,
            )

            # Set auto-stop timer
            self._timer = threading.Timer(
                self.duration_minutes * 60,
                self._auto_stop,
            )
            self._timer.daemon = True
            self._timer.start()

            logger.info(
                f"Session started: {session_id} | "
                f"Subject: {subject_id} | "
                f"Duration: {self.duration_minutes} min | "
                f"Ends at: {end_time.strftime('%H:%M:%S')}"
            )

            return self._current_session

    def stop_session(self) -> Optional[AttendanceSession]:
        """
        Manually stop the current session.

        Returns:
            The stopped session, or None if no active session.
        """
        with self._lock:
            if not self._current_session:
                logger.warning("No active session to stop")
                return None

            self._current_session.status = SessionStatus.STOPPED
            self._cancel_timer()

            session = self._current_session
            logger.info(
                f"Session stopped manually: {session.session_id} | "
                f"Students marked: {session.marked_count}"
            )

            return session

    def _auto_stop(self) -> None:
        """Auto-stop callback when session timer expires."""
        with self._lock:
            if self._current_session and self._current_session.status == SessionStatus.ACTIVE:
                self._complete_current_session()
                logger.info("Session auto-stopped after timer expiry")

                if self._on_session_end_callback:
                    try:
                        self._on_session_end_callback(self._current_session)
                    except Exception as e:
                        logger.error(f"Session end callback error: {e}")

    def _complete_current_session(self) -> None:
        """Mark current session as completed."""
        if self._current_session:
            self._current_session.status = SessionStatus.COMPLETED
            self._cancel_timer()

    def _cancel_timer(self) -> None:
        """Cancel the auto-stop timer."""
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def is_session_active(self) -> bool:
        """Check if there is an active, non-expired session."""
        if not self._current_session:
            return False

        if self._current_session.status != SessionStatus.ACTIVE:
            return False

        if self._current_session.is_expired:
            with self._lock:
                self._complete_current_session()
            return False

        return True

    def is_already_marked(self, registration_number: str) -> bool:
        """
        Check if a student has already been marked in the current session.

        Args:
            registration_number: Student's registration number.

        Returns:
            True if already marked, False otherwise.
        """
        if not self._current_session:
            return False
        return registration_number in self._current_session.recognized_students

    def mark_student(
        self,
        registration_number: str,
        name: str = "",
        confidence: float = 0.0,
        frame_number: int = 0,
    ) -> bool:
        """
        Mark a student's attendance in the current session.

        Args:
            registration_number: Student's registration number.
            name: Student's name.
            confidence: Recognition confidence score.
            frame_number: Frame number when recognized.

        Returns:
            True if marked successfully, False if already marked or no active session.
        """
        if not self.is_session_active():
            logger.warning("Cannot mark student — no active session")
            return False

        if self.is_already_marked(registration_number):
            logger.debug(f"Student {registration_number} already marked")
            return False

        with self._lock:
            self._current_session.recognized_students[registration_number] = (
                RecognizedStudent(
                    registration_number=registration_number,
                    name=name,
                    confidence=confidence,
                    recognized_at=datetime.now(),
                    frame_number=frame_number,
                )
            )

        logger.info(
            f"Attendance marked: {registration_number} ({name}) — "
            f"Confidence: {confidence:.2%}"
        )
        return True

    def get_session_results(self) -> List[Dict]:
        """
        Get the recognition results for the current/last session.

        Returns:
            List of recognized student records.
        """
        if not self._current_session:
            return []

        return [
            {
                "registrationNumber": student.registration_number,
                "name": student.name,
                "confidence": student.confidence,
                "recognizedAt": student.recognized_at.isoformat(),
                "frameNumber": student.frame_number,
            }
            for student in self._current_session.recognized_students.values()
        ]

    def get_session_info(self) -> Optional[Dict]:
        """Get info about the current session."""
        if not self._current_session:
            return None

        session = self._current_session
        return {
            "sessionId": session.session_id,
            "subjectId": session.subject_id,
            "teacherId": session.teacher_id,
            "startTime": session.start_time.isoformat(),
            "endTime": session.end_time.isoformat(),
            "status": session.status.value,
            "timeRemaining": session.time_remaining,
            "markedCount": session.marked_count,
        }

    def set_on_session_end(self, callback) -> None:
        """
        Register a callback for when the session ends automatically.

        Args:
            callback: Function that receives the ended AttendanceSession.
        """
        self._on_session_end_callback = callback

    def reset(self) -> None:
        """Reset the session manager to idle state."""
        self._cancel_timer()
        self._current_session = None
        logger.info("Session manager reset")
