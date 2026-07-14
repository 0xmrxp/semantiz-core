"""Sentence-transformer wrapper for text-to-vector encoding."""

from __future__ import annotations

import numpy as np
import structlog

logger = structlog.get_logger(__name__)


class EmbeddingService:
    """Wraps sentence-transformers for text-to-vector encoding.

    The model is loaded lazily on the first call so startup is fast and
    we don't pay the cost if the service is never used in a given process.
    """

    def __init__(self, model_name: str, batch_size: int = 32) -> None:
        self.model_name = model_name
        self.batch_size = batch_size
        self._model = None  # loaded on first use

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _load_model(self) -> None:
        from sentence_transformers import SentenceTransformer

        logger.info("loading embedding model", model=self.model_name)
        self._model = SentenceTransformer(self.model_name)
        logger.info("embedding model loaded", dim=self.dim)

    def _ensure_model(self) -> None:
        if self._model is None:
            self._load_model()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def encode(self, text: str) -> list[float]:
        """Encode a single string into a normalized float vector."""
        self._ensure_model()
        vec: np.ndarray = self._model.encode(  # type: ignore[union-attr]
            text,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vec.tolist()

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        """Batch-encode multiple strings for efficiency.

        Returns one float list per input text, all normalized to unit length.
        """
        self._ensure_model()
        vecs: np.ndarray = self._model.encode(  # type: ignore[union-attr]
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vecs.tolist()

    @property
    def dim(self) -> int:
        """Embedding dimensionality (requires model to be loaded)."""
        self._ensure_model()
        return self._model.get_sentence_embedding_dimension()  # type: ignore[union-attr]
