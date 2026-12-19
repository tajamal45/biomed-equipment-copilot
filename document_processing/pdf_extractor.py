"""PDF text extraction preserving page numbers. PyMuPDF first, pdfplumber fallback."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class PageText:
    page_number: int  # 1-based, as printed in a PDF reader
    text: str


def extract_pages(data: bytes) -> list[PageText]:
    try:
        import pymupdf as fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        pages = [PageText(i + 1, (page.get_text("text") or "").strip())
                 for i, page in enumerate(doc)]
        doc.close()
        if any(p.text for p in pages):
            return pages
    except ImportError:
        pass
    except Exception:
        pass  # fall through to pdfplumber
    try:
        import io
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return [PageText(i + 1, (p.extract_text() or "").strip())
                    for i, p in enumerate(pdf.pages)]
    except ImportError as e:
        raise RuntimeError("Install PyMuPDF or pdfplumber to process PDFs.") from e
