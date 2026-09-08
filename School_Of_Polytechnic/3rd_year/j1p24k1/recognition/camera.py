"""
Modular Camera Module
======================
Provides a unified camera interface that can switch between:
  - Local webcam (cv2.VideoCapture index)
  - ESP32-CAM HTTP stream URL

To switch to ESP32-CAM, simply change the source:
    camera = CameraSource(source="http://<ESP32_IP>/stream")

Thread-safe frame capture is provided for non-blocking reads.
"""

import cv2
import logging
import threading
import time
from typing import Optional, Tuple, Union
import numpy as np

logger = logging.getLogger(__name__)


class CameraSource:
    """
    Modular camera abstraction.

    Supports:
        - Integer index for local webcam (default: 0)
        - String URL for IP camera / ESP32-CAM stream

    Usage:
        cam = CameraSource(source=0)        # Laptop webcam
        cam = CameraSource(source="http://192.168.1.100:81/stream")  # ESP32-CAM
    """

    def __init__(
        self,
        source: Union[int, str] = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
    ):
        """
        Initialize camera source.

        Args:
            source: Camera index (int) or stream URL (str).
            width: Desired frame width.
            height: Desired frame height.
            fps: Desired frames per second.
        """
        self.source = source
        self.width = width
        self.height = height
        self.fps = fps

        self._capture: Optional[cv2.VideoCapture] = None
        self._lock = threading.Lock()
        self._frame: Optional[np.ndarray] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._frame_count = 0

    def open(self) -> bool:
        """
        Open the camera connection.

        Returns:
            True if camera opened successfully, False otherwise.
        """
        try:
            logger.info(f"Opening camera source: {self.source}")

            if isinstance(self.source, str):
                # ESP32-CAM or IP camera stream
                self._capture = cv2.VideoCapture(self.source)
            else:
                # Local webcam
                self._capture = cv2.VideoCapture(self.source, cv2.CAP_DSHOW)

            if not self._capture.isOpened():
                logger.error(f"Failed to open camera source: {self.source}")
                return False

            # Set camera properties for local webcam
            if isinstance(self.source, int):
                self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                self._capture.set(cv2.CAP_PROP_FPS, self.fps)

            # Start background frame capture thread
            self._running = True
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._thread.start()

            logger.info(
                f"Camera opened successfully. Resolution: {self.width}x{self.height}"
            )
            return True

        except Exception as e:
            logger.error(f"Error opening camera: {e}")
            return False

    def _capture_loop(self) -> None:
        """Background thread that continuously captures frames."""
        while self._running:
            if self._capture and self._capture.isOpened():
                ret, frame = self._capture.read()
                if ret:
                    with self._lock:
                        self._frame = frame
                        self._frame_count += 1
                else:
                    logger.warning("Failed to read frame from camera")
                    time.sleep(0.1)  # Brief pause before retry
            else:
                time.sleep(0.1)

    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read the latest captured frame (thread-safe).

        Returns:
            Tuple of (success: bool, frame: np.ndarray or None)
        """
        with self._lock:
            if self._frame is not None:
                return True, self._frame.copy()
            return False, None

    def is_opened(self) -> bool:
        """Check if camera is currently open and active."""
        return (
            self._capture is not None
            and self._capture.isOpened()
            and self._running
        )

    def get_frame_count(self) -> int:
        """Get total number of frames captured."""
        return self._frame_count

    def release(self) -> None:
        """Release camera resources and stop capture thread."""
        logger.info("Releasing camera resources")
        self._running = False

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

        if self._capture:
            self._capture.release()
            self._capture = None

        self._frame = None
        self._frame_count = 0
        logger.info("Camera released successfully")

    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.release()
        return False

    def __del__(self):
        """Destructor — ensure resources are released."""
        self.release()
