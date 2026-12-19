"""Persist extracted chunks linked to manual + page. Skips re-indexing duplicates."""
from __future__ import annotations
import hashlib
from database.models import Manual, ManualChunk
from document_processing.chunking import chunk_pages
from document_processing.pdf_extractor import extract_pages


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def index_manual(session, manual: Manual, data: bytes) -> int:
    pages = extract_pages(data)
    manual.page_count = len(pages)
    chunks = chunk_pages(pages)
    if not chunks:
        manual.processing_status = "Failed"
        manual.processing_error = ("No extractable text found. The PDF may be scanned images; "
                                   "OCR it first, then re-upload.")
        return 0
    session.query(ManualChunk).filter_by(manual_id=manual.id).delete()
    for c in chunks:
        session.add(ManualChunk(manual_id=manual.id, page_number=c.page_number,
                                section_heading=c.section_heading, chunk_text=c.text,
                                embedding_reference=f"bm25:manual-{manual.id}:p{c.page_number}"))
    manual.processing_status = "Indexed"
    manual.processing_error = ""
    return len(chunks)
