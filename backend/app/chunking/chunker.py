"""Chunking engine implementing Simple (fixed-size) and Semantic chunking."""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from app.embeddings.embedder import EmbeddingEngine
from app.extraction.extractor import ExtractedPage


@dataclass
class ChunkData:
    chunk_id: str
    document_id: str
    document_name: str
    file_hash: str
    chunking_strategy: str
    chunk_index: int
    page_number: Optional[int]
    page_range: Optional[str]
    text: str
    char_count: int
    metadata: Dict[str, Any] = field(default_factory=dict)


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences while preserving meaningful boundaries."""
    raw = re.split(r"(?<=[.!?])\s+|\n{2,}", text.strip())
    sentences = [s.strip() for s in raw if s and s.strip()]
    return sentences


def simple_chunk_pages(
    pages: List[ExtractedPage],
    document_id: str,
    document_name: str,
    file_hash: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> List[ChunkData]:
    """Fixed-size character chunking with overlap and page metadata preservation."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size.")

    chunks: List[ChunkData] = []
    chunk_idx = 0
    created_ts = datetime.now(timezone.utc).isoformat()

    for page in pages:
        text = page.text.strip()
        if not text:
            continue

        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            # Prefer breaking on whitespace if we are not at the end
            if end < text_len:
                ws = text.rfind(" ", start + int(chunk_size * 0.6), end)
                if ws > start:
                    end = ws

            segment = text[start:end].strip()
            if segment:
                cid = f"{document_id}_simple_{chunk_idx}"
                page_str = str(page.page_number) if page.page_number is not None else "unavailable"
                chunks.append(
                    ChunkData(
                        chunk_id=cid,
                        document_id=document_id,
                        document_name=document_name,
                        file_hash=file_hash,
                        chunking_strategy="simple",
                        chunk_index=chunk_idx,
                        page_number=page.page_number,
                        page_range=page_str,
                        text=segment,
                        char_count=len(segment),
                        metadata={
                            "chunk_id": cid,
                            "document_id": document_id,
                            "document_name": document_name,
                            "file_hash": file_hash,
                            "page_number": page.page_number if page.page_number is not None else -1,
                            "page_range": page_str,
                            "chunk_index": chunk_idx,
                            "chunking_strategy": "simple",
                            "created_at": created_ts,
                        },
                    )
                )
                chunk_idx += 1

            if end >= text_len:
                break
            next_start = end - overlap
            if next_start <= start:
                next_start = end
            start = next_start

    return chunks


def semantic_chunk_pages(
    pages: List[ExtractedPage],
    document_id: str,
    document_name: str,
    file_hash: str,
    embed_fn: Callable[[List[str]], List[List[float]]],
    similarity_threshold: float = 0.65,
    max_chunk_size: int = 1800,
) -> List[ChunkData]:
    """Meaning-based semantic chunking using sentence embeddings and cosine similarity."""
    sentence_records: List[tuple[Optional[int], str]] = []
    for page in pages:
        for sent in _split_sentences(page.text):
            sentence_records.append((page.page_number, sent))

    if not sentence_records:
        return []

    sentences = [s for _, s in sentence_records]
    embeddings = embed_fn(sentences)

    groups: List[List[tuple[Optional[int], str]]] = [[sentence_records[0]]]
    current_len = len(sentence_records[0][1])

    for i in range(1, len(sentence_records)):
        page_num, sent = sentence_records[i]
        sim = EmbeddingEngine.cosine_similarity(embeddings[i - 1], embeddings[i])

        should_split = (sim < similarity_threshold) or (current_len + len(sent) + 1 > max_chunk_size)
        if should_split:
            groups.append([(page_num, sent)])
            current_len = len(sent)
        else:
            groups[-1].append((page_num, sent))
            current_len += len(sent) + 1

    created_ts = datetime.now(timezone.utc).isoformat()
    chunks: List[ChunkData] = []
    for idx, group in enumerate(groups):
        text = " ".join(s for _, s in group).strip()
        if not text:
            continue
        pages_in_group = sorted({p for p, _ in group if p is not None})
        first_page = pages_in_group[0] if pages_in_group else None
        if not pages_in_group:
            page_range = "unavailable"
        elif len(pages_in_group) == 1:
            page_range = str(pages_in_group[0])
        else:
            page_range = f"{pages_in_group[0]}-{pages_in_group[-1]}"

        cid = f"{document_id}_semantic_{idx}"
        chunks.append(
            ChunkData(
                chunk_id=cid,
                document_id=document_id,
                document_name=document_name,
                file_hash=file_hash,
                chunking_strategy="semantic",
                chunk_index=idx,
                page_number=first_page,
                page_range=page_range,
                text=text,
                char_count=len(text),
                metadata={
                    "chunk_id": cid,
                    "document_id": document_id,
                    "document_name": document_name,
                    "file_hash": file_hash,
                    "page_number": first_page if first_page is not None else -1,
                    "page_range": page_range,
                    "chunk_index": idx,
                    "chunking_strategy": "semantic",
                    "created_at": created_ts,
                },
            )
        )

    return chunks
