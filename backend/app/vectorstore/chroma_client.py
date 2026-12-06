"""Persistent ChromaDB client and collection management."""

from typing import Any, Dict, List, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import get_settings
from app.core.logging import logger


COLLECTION_MAP = {
    "simple": "docueval_simple",
    "semantic": "docueval_semantic",
}


class ChromaVectorStore:
    """Manages persistent ChromaDB collections for DocuEval."""

    def __init__(self, persist_directory: Optional[str] = None):
        settings = get_settings()
        self.persist_directory = persist_directory or str(settings.chroma_path)
        self._client = None

    @property
    def client(self) -> chromadb.PersistentClient:
        if self._client is None:
            self._client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    def get_collection_name(self, strategy: str) -> str:
        return COLLECTION_MAP.get(strategy, "docueval_simple")

    def get_or_create_collection(self, strategy: str = "simple"):
        name = self.get_collection_name(strategy)
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine", "strategy": strategy},
        )

    def add_chunks(
        self,
        strategy: str,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        if not ids:
            return
        collection = self.get_or_create_collection(strategy)
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info("Upserted %d chunks into ChromaDB collection '%s'", len(ids), collection.name)

    def query(
        self,
        strategy: str,
        query_embedding: List[float],
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        collection = self.get_or_create_collection(strategy)
        count = collection.count()
        if count == 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        n_results = min(top_k, count)
        kwargs: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        return collection.query(**kwargs)

    def delete_document_vectors(self, document_id: str) -> None:
        """Delete all vectors belonging to a document across all collections."""
        for strategy in COLLECTION_MAP:
            try:
                collection = self.get_or_create_collection(strategy)
                existing = collection.get(where={"document_id": document_id})
                if existing and existing.get("ids"):
                    collection.delete(where={"document_id": document_id})
                    logger.info(
                        "Deleted %d vectors for document %s from '%s'",
                        len(existing["ids"]),
                        document_id,
                        collection.name,
                    )
            except Exception as exc:
                logger.warning("Error deleting vectors for %s from %s: %s", document_id, strategy, exc)

    def reset_collection(self, strategy: str) -> None:
        name = self.get_collection_name(strategy)
        try:
            self.client.delete_collection(name=name)
        except Exception:
            pass
        self.get_or_create_collection(strategy)

    def get_stats(self) -> Dict[str, Any]:
        stats: Dict[str, Any] = {"collections": {}, "total_vectors": 0}
        for strategy, name in COLLECTION_MAP.items():
            try:
                col = self.get_or_create_collection(strategy)
                count = col.count()
                stats["collections"][name] = count
                stats["total_vectors"] += count
            except Exception as exc:
                stats["collections"][name] = f"error: {exc}"
        return stats

    def health_check(self) -> Dict[str, Any]:
        try:
            self.client.heartbeat()
            stats = self.get_stats()
            return {"status": "healthy", "details": stats}
        except Exception as exc:
            return {"status": "unhealthy", "error": str(exc)}


_vector_store: Optional[ChromaVectorStore] = None


def get_vector_store() -> ChromaVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = ChromaVectorStore()
    return _vector_store
