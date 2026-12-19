"""Chunk page text, preserving page number and nearest heading per chunk."""
from __future__ import annotations
import re
from dataclasses import dataclass
from document_processing.pdf_extractor import PageText

_HEADING = re.compile(r"^(\d+(\.\d+)*\s+[A-Z].{2,80}|[A-Z][A-Z0-9 ,\-/]{4,80})$")


@dataclass
class Chunk:
    page_number: int
    section_heading: str
    text: str


def _heading_of(lines: list[str], current: str) -> str:
    for line in lines[:6]:
        s = line.strip()
        if 4 <= len(s) <= 90 and _HEADING.match(s) and not s.endswith("."):
            return s
    return current


def chunk_pages(pages: list[PageText], max_chars: int = 1400, overlap: int = 180) -> list[Chunk]:
    chunks: list[Chunk] = []
    heading = ""
    for page in pages:
        if not page.text:
            continue
        heading = _heading_of(page.text.splitlines(), heading)
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page.text) if p.strip()]
        buf = ""
        for para in paragraphs or [page.text]:
            if len(buf) + len(para) + 1 <= max_chars:
                buf = f"{buf}\n{para}".strip()
            else:
                if buf:
                    chunks.append(Chunk(page.page_number, heading, buf))
                # long paragraph: hard-split with overlap
                while len(para) > max_chars:
                    chunks.append(Chunk(page.page_number, heading, para[:max_chars]))
                    para = para[max_chars - overlap:]
                buf = para
        if buf:
            chunks.append(Chunk(page.page_number, heading, buf))
    return chunks
