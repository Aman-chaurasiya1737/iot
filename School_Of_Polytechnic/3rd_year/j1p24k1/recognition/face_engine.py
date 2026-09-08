"""
Face Engine — InsightFace Wrapper
==================================
Handles face detection and 512-dimensional embedding extraction
using the InsightFace `buffalo_l` pretrained model.

The model is automatically downloaded on first use (~300MB).
Supports GPU acceleration via ONNX Runtime providers.
"""

import cv2
import logging
import numpy as np
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DetectedFace:
    """Represents a single detected face in a frame."""
    bbox: np.ndarray          # [x1, y1, x2, y2]
    embedding: np.ndarray     # 512-d normalized vector
    confidence: float         # Detection confidence score
    landmark: np.ndarray      # 5-point facial landmarks


class FaceEngine:
    """
    InsightFace-based face detection and embedding extraction engine.

    Uses the `buffalo_l` model which provides:
    - Face detection (RetinaFace)
    - Face recognition embeddings (ArcFace)

    The model auto-downloads on first run.
    """

    def __init__(
        self,
        model_name: str = "buffalo_l",
        det_size: tuple = (640, 640),
        det_thresh: float = 0.5,
        ctx_id: int = 0,
    ):
        """
        Initialize the face engine.

        Args:
            model_name: InsightFace model pack name.
            det_size: Detection input size (width, height).
            det_thresh: Minimum detection confidence threshold.
            ctx_id: GPU device ID (0 for GPU, -1 for CPU).
        """
        self.model_name = model_name
        self.det_size = det_size
        self.det_thresh = det_thresh
        self.ctx_id = ctx_id
        self._app = None
        self._initialized = False

    def initialize(self) -> bool:
        """
        Load and prepare the InsightFace model.

        Returns:
            True if initialization succeeded.
        """
        try:
            import insightface
            from insightface.app import FaceAnalysis

            logger.info(
                f"Initializing FaceEngine with model '{self.model_name}' "
                f"(det_size={self.det_size}, ctx_id={self.ctx_id})"
            )

            self._app = FaceAnalysis(
                name=self.model_name,
                providers=[
                    "CUDAExecutionProvider",
                    "CPUExecutionProvider",
                ],
            )
            self._app.prepare(
                ctx_id=self.ctx_id,
                det_size=self.det_size,
                det_thresh=self.det_thresh,
            )
            self._initialized = True
            logger.info("FaceEngine initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize FaceEngine: {e}")
            self._initialized = False
            return False

    @property
    def is_ready(self) -> bool:
        """Check if the engine is initialized and ready."""
        return self._initialized and self._app is not None

    def detect_faces(self, frame: np.ndarray) -> List[DetectedFace]:
        """
        Detect all faces in a frame and extract embeddings.

        Args:
            frame: BGR image as numpy array (from OpenCV).

        Returns:
            List of DetectedFace objects with bbox, embedding, confidence.
        """
        if not self.is_ready:
            logger.error("FaceEngine not initialized. Call initialize() first.")
            return []

        try:
            # InsightFace expects BGR images (OpenCV default)
            faces = self._app.get(frame)
            detected = []

            for face in faces:
                detected.append(
                    DetectedFace(
                        bbox=face.bbox.astype(int),
                        embedding=face.normed_embedding,
                        confidence=float(face.det_score),
                        landmark=face.landmark_2d_106
                        if hasattr(face, "landmark_2d_106")
                        else face.kps,
                    )
                )

            return detected

        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return []

    def get_embedding_from_image(self, image_path: str) -> Optional[np.ndarray]:
        """
        Extract face embedding from a single image file.

        Args:
            image_path: Path to the image file.

        Returns:
            512-d embedding vector, or None if no face detected.
        """
        if not self.is_ready:
            logger.error("FaceEngine not initialized.")
            return None

        try:
            img = cv2.imread(image_path)
            if img is None:
                logger.warning(f"Could not read image: {image_path}")
                return None

            faces = self._app.get(img)
            if not faces:
                logger.warning(f"No face detected in: {image_path}")
                return None

            # Return the embedding of the largest face (by bounding box area)
            largest_face = max(
                faces,
                key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]),
            )
            return largest_face.normed_embedding

        except Exception as e:
            logger.error(f"Embedding extraction error for {image_path}: {e}")
            return None

    def draw_results(
        self,
        frame: np.ndarray,
        faces: List[Dict[str, Any]],
    ) -> np.ndarray:
        """
        Draw bounding boxes and labels on a frame.

        Args:
            frame: Original BGR frame.
            faces: List of dicts with keys:
                   'bbox', 'name', 'confidence', 'is_known'

        Returns:
            Annotated frame copy.
        """
        annotated = frame.copy()

        for face_info in faces:
            bbox = face_info["bbox"]
            name = face_info.get("name", "UNKNOWN")
            confidence = face_info.get("confidence", 0.0)
            is_known = face_info.get("is_known", False)

            x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])

            # Green for known, Red for unknown
            color = (0, 200, 0) if is_known else (0, 0, 220)
            thickness = 2

            # Draw bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, thickness)

            # Prepare label
            if is_known:
                label = f"{name} ({confidence:.1%})"
            else:
                label = "UNKNOWN"

            # Draw label background
            (label_w, label_h), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1
            )
            cv2.rectangle(
                annotated,
                (x1, y1 - label_h - 10),
                (x1 + label_w + 5, y1),
                color,
                -1,
            )

            # Draw label text
            cv2.putText(
                annotated,
                label,
                (x1 + 2, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        return annotated
