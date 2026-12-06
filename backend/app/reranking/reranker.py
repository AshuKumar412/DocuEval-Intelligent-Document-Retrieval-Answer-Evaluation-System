"""Cross-Encoder reranking engine using SentenceTransformers."""

import re
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.core.logging import logger


class RerankerEngine:
    """Scores (query, document_chunk) pairs using a CrossEncoder model."""

    def __init__(self, model_name: Optional[str] = None, use_mock: Optional[bool] = None):
        settings = get_settings()
        self.model_name = model_name or settings.RERANKER_MODEL
        self.use_mock = settings.USE_MOCK_EMBEDDINGS if use_mock is None else use_mock
        self._model = None

    def _load_model(self):
        if self.use_mock:
            return None
        if self._model is None:
            from sentence_transformers import CrossEncoder

            logger.info("Loading CrossEncoder reranker model: %s", self.model_name)
            self._model = CrossEncoder(self.model_name)
            logger.info("CrossEncoder reranker loaded")
        return self._model

    @staticmethod
    def _mock_score(query: str, text: str) -> float:
        q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
        t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
        if not q_tokens or not t_tokens:
            return 0.0
        overlap = len(q_tokens & t_tokens)
        return float(overlap / len(q_tokens))

    def score_pairs(self, query: str, texts: List[str]) -> List[float]:
        if not texts:
            return []
        if self.use_mock:
            return [self._mock_score(query, t) for t in texts]

        model = self._load_model()
        pairs: List[Tuple[str, str]] = [(query, t) for t in texts]
        scores = model.predict(pairs, show_progress_bar=False)
        return [float(s) for s in scores]


_reranker_engine: Optional[RerankerEngine] = None


def get_reranker_engine() -> RerankerEngine:
    global _reranker_engine
    settings = get_settings()
    if (
        _reranker_engine is None
        or _reranker_engine.model_name != settings.RERANKER_MODEL
        or _reranker_engine.use_mock != settings.USE_MOCK_EMBEDDINGS
    ):
        _reranker_engine = RerankerEngine(
            model_name=settings.RERANKER_MODEL,
            use_mock=settings.USE_MOCK_EMBEDDINGS,
        )
    return _reranker_engine
