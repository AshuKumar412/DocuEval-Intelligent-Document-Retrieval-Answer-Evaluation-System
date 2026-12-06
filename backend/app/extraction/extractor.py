"""Text extraction engine for PDF, DOCX, and TXT documents."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import pymupdf as fitz  # PyMuPDF
from docx import Document as DocxDocument


@dataclass
class ExtractedPage:
    page_number: Optional[int]
    text: str


@dataclass
class ExtractionResult:
    pages: List[ExtractedPage]
    page_count: Optional[int]
    metadata: Dict[str, Any] = field(default_factory=dict)
    is_scanned_pdf: bool = False
    warnings: List[str] = field(default_factory=list)


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving paragraph structure."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(file_path: Path) -> ExtractionResult:
    """Extract text page by page from a PDF using PyMuPDF."""
    try:
        doc = fitz.open(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupted or unreadable PDF file: {exc}") from exc

    try:
        page_count = len(doc)
        if page_count == 0:
            raise ValueError("PDF document has 0 pages.")

        pages: List[ExtractedPage] = []
        total_chars = 0
        empty_pages = 0

        for idx, page in enumerate(doc):
            raw_text = page.get_text("text") or ""
            cleaned = clean_text(raw_text)
            if not cleaned:
                empty_pages += 1
            else:
                total_chars += len(cleaned)
                pages.append(ExtractedPage(page_number=idx + 1, text=cleaned))

        # Detect scanned / image-only PDF
        is_scanned = total_chars == 0 or (page_count > 0 and (total_chars / page_count) < 20 and empty_pages == page_count)
        if total_chars == 0:
            raise ValueError(
                "No extractable text found in PDF. This appears to be a scanned or image-only PDF. "
                "OCR is not enabled in this pipeline; please provide a text-searchable PDF."
            )

        warnings: List[str] = []
        if empty_pages > 0:
            warnings.append(f"{empty_pages} of {page_count} page(s) contained no extractable text.")

        raw_meta = doc.metadata or {}
        metadata = {
            "title": raw_meta.get("title") or "",
            "author": raw_meta.get("author") or "",
            "subject": raw_meta.get("subject") or "",
            "empty_pages": empty_pages,
        }
        return ExtractionResult(
            pages=pages,
            page_count=page_count,
            metadata=metadata,
            is_scanned_pdf=is_scanned,
            warnings=warnings,
        )
    finally:
        doc.close()


def extract_docx(file_path: Path) -> ExtractionResult:
    """Extract paragraphs and tables from a DOCX document."""
    try:
        doc = DocxDocument(str(file_path))
    except Exception as exc:
        raise ValueError(f"Corrupted or unreadable DOCX file: {exc}") from exc

    parts: List[str] = []
    for para in doc.paragraphs:
        txt = clean_text(para.text)
        if txt:
            parts.append(txt)

    for table in doc.tables:
        for row in table.rows:
            cells = [clean_text(cell.text) for cell in row.cells]
            row_text = " | ".join(c for c in cells if c)
            if row_text:
                parts.append(row_text)

    full_text = "\n\n".join(parts).strip()
    if not full_text:
        raise ValueError("DOCX document contains no extractable text.")

    core = doc.core_properties
    metadata = {
        "title": core.title or "",
        "author": core.author or "",
        "page_attribution": "unavailable_for_docx",
    }
    return ExtractionResult(
        pages=[ExtractedPage(page_number=None, text=full_text)],
        page_count=None,
        metadata=metadata,
        warnings=["Exact page numbers are unavailable for DOCX files; document-level references are preserved."],
    )


def extract_txt(file_path: Path) -> ExtractionResult:
    """Extract text from a TXT file with encoding fallback."""
    raw_bytes = file_path.read_bytes()
    if not raw_bytes.strip():
        raise ValueError("TXT file is empty.")

    decoded: Optional[str] = None
    used_encoding = "utf-8"
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            decoded = raw_bytes.decode(enc)
            used_encoding = enc
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise ValueError("Unable to decode TXT file with supported encodings (UTF-8, CP1252, Latin-1).")

    cleaned = clean_text(decoded)
    if not cleaned:
        raise ValueError("TXT file contains no extractable text.")

    return ExtractionResult(
        pages=[ExtractedPage(page_number=None, text=cleaned)],
        page_count=None,
        metadata={"encoding": used_encoding, "page_attribution": "unavailable_for_txt"},
        warnings=["Exact page numbers are unavailable for TXT files; document-level references are preserved."],
    )


def extract_document(file_path: Path, file_type: str) -> ExtractionResult:
    """Dispatch extraction by file type."""
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return extract_pdf(file_path)
    if ft == "docx":
        return extract_docx(file_path)
    if ft == "txt":
        return extract_txt(file_path)
    raise ValueError(f"Unsupported file type: {file_type}")
