"""
Face Recognizer
================
Loads pre-computed student embeddings and identifies faces
by comparing against stored embeddings using cosine similarity.
"""

import os
import logging
import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class FaceRecognizer:
    """
    Identifies detected faces by comparing embeddings against
    the stored student embedding database.

    Uses cosine similarity for comparison.
    """

    def __init__(
        self,
        embeddings_dir: str,
        similarity_threshold: float = 0.5,
    ):
        """
        Initialize the face recognizer.

        Args:
            embeddings_dir: Path to directory containing .npy embedding files.
            similarity_threshold: Minimum cosine similarity to consider a match.
                                  Higher = stricter. Recommended: 0.4-0.6
        """
        self.embeddings_dir = Path(embeddings_dir)
        self.similarity_threshold = similarity_threshold

        # In-memory database: reg_number -> embedding vector
        self._embeddings_db: Dict[str, np.ndarray] = {}
        self._loaded = False

    def load_embeddings(self) -> int:
        """
        Load all .npy embedding files into memory.

        Returns:
            Number of embeddings loaded.
        """
        self._embeddings_db.clear()

        if not self.embeddings_dir.exists():
            logger.warning(f"Embeddings directory not found: {self.embeddings_dir}")
            return 0

        npy_files = list(self.embeddings_dir.glob("*.npy"))
        logger.info(f"Loading {len(npy_files)} embedding files...")

        for npy_file in npy_files:
            try:
                reg_number = npy_file.stem  # e.g., "23CE001"
                embedding = np.load(str(npy_file))
                self._embeddings_db[reg_number] = embedding
            except Exception as e:
                logger.error(f"Failed to load embedding {npy_file.name}: {e}")

        self._loaded = True
        logger.info(f"Loaded {len(self._embeddings_db)} student embeddings")
        return len(self._embeddings_db)

    def reload_embeddings(self) -> int:
        """Force reload all embeddings from disk."""
        logger.info("Reloading embeddings...")
        return self.load_embeddings()

    @property
    def is_loaded(self) -> bool:
        """Check if embeddings have been loaded."""
        return self._loaded

    @property
    def student_count(self) -> int:
        """Get the number of registered students."""
        return len(self._embeddings_db)

    @property
    def registered_students(self) -> list:
        """Get list of registered student registration numbers."""
        return sorted(self._embeddings_db.keys())

    def _cosine_similarity(
        self, embedding1: np.ndarray, embedding2: np.ndarray
    ) -> float:
        """
        Compute cosine similarity between two embedding vectors.

        Args:
            embedding1: First embedding vector.
            embedding2: Second embedding vector.

        Returns:
            Cosine similarity score in range [-1, 1].
        """
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(dot_product / (norm1 * norm2))

    def identify(
        self, embedding: np.ndarray
    ) -> Tuple[str, float]:
        """
        Identify a face by comparing its embedding against stored embeddings.

        Args:
            embedding: 512-d face embedding vector to identify.

        Returns:
            Tuple of (registration_number, similarity_score).
            Returns ("UNKNOWN", 0.0) if no match exceeds threshold.
        """
        if not self._embeddings_db:
            return "UNKNOWN", 0.0

        best_match = "UNKNOWN"
        best_score = 0.0

        for reg_number, stored_embedding in self._embeddings_db.items():
            similarity = self._cosine_similarity(embedding, stored_embedding)

            if similarity > best_score:
                best_score = similarity
                best_match = reg_number

        # Check if best match exceeds threshold
        if best_score >= self.similarity_threshold:
            logger.debug(
                f"Identified: {best_match} (similarity: {best_score:.4f})"
            )
            return best_match, best_score
        else:
            logger.debug(
                f"No match found. Best: {best_match} ({best_score:.4f}) "
                f"< threshold ({self.similarity_threshold})"
            )
            return "UNKNOWN", best_score

    def identify_multiple(
        self, embedding: np.ndarray, top_k: int = 3
    ) -> list:
        """
        Get top-k matches for an embedding.

        Args:
            embedding: Face embedding to compare.
            top_k: Number of top matches to return.

        Returns:
            List of (reg_number, similarity) tuples, sorted by similarity desc.
        """
        scores = []
        for reg_number, stored_embedding in self._embeddings_db.items():
            similarity = self._cosine_similarity(embedding, stored_embedding)
            scores.append((reg_number, similarity))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
