"""Local embedding engine using Sentence Transformers (with deterministic test mode)."""

import hashlib
import math
import re
from typing import List, Optional
import numpy as np

from app.core.config import get_settings
from app.core.logging import logger


class EmbeddingEngine:
    """Generates normalized embeddings locally via SentenceTransformers."""

    def __init__(self, model_name: Optional[str] = None, use_mock: Optional[bool] = None):
        settings = get_settings()
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.use_mock = settings.USE_MOCK_EMBEDDINGS if use_mock is None else use_mock
        self._model = None
        self._dimension: Optional[int] = 384 if self.use_mock else None

    def _load_model(self):
        if self.use_mock:
            return None
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self.model_name)
            self._model = SentenceTransformer(self.model_name)
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info("Embedding model loaded (dim=%d)", self._dimension)
        return self._model

    @property
    def dimension(self) -> int:
        if self._dimension is not None:
            return self._dimension
        self._load_model()
        return self._dimension or 384

    def _mock_embed(self, text: str, dim: int = 384) -> List[float]:
        """Deterministic token-hashed unit vector for offline/CI unit tests."""
        vec = np.zeros(dim, dtype=np.float32)
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec.tolist()
        for tok in tokens:
            h = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(h[:4], "little") % dim
            sign = 1.0 if (h[4] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        if not texts:
            return []
        if self.use_mock:
            return [self._mock_embed(t) for t in texts]

        model = self._load_model()
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        result = [v.tolist() for v in vectors]
        if result and len(result[0]) != self.dimension:
            raise ValueError(
                f"Embedding dimension mismatch: expected {self.dimension}, got {len(result[0])}"
            )
        return result

    def embed_query(self, query: str) -> List[float]:
        if not query or not query.strip():
            raise ValueError("Query text cannot be empty.")
        return self.embed_texts([query])[0]

    @staticmethod
    def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
        if len(vec_a) != len(vec_b) or not vec_a:
            return 0.0
        a = np.asarray(vec_a, dtype=np.float32)
        b = np.asarray(vec_b, dtype=np.float32)
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0.0 or math.isnan(denom):
            return 0.0
        return float(np.dot(a, b) / denom)


_embedding_engine: Optional[EmbeddingEngine] = None


def get_embedding_engine() -> EmbeddingEngine:
    global _embedding_engine
    settings = get_settings()
    if (
        _embedding_engine is None
        or _embedding_engine.model_name != settings.EMBEDDING_MODEL
        or _embedding_engine.use_mock != settings.USE_MOCK_EMBEDDINGS
    ):
        _embedding_engine = EmbeddingEngine(
            model_name=settings.EMBEDDING_MODEL,
            use_mock=settings.USE_MOCK_EMBEDDINGS,
        )
    return _embedding_engine
