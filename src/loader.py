"""PDF / text loading. Keeps page numbers so we can cite them later."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class Page:
    number: int  # 1-based
    text: str


def load_pdf(data: bytes) -> List[Page]:
    """Read a text-based PDF from raw bytes (scanned PDFs need OCR - not supported yet)."""
    import fitz  # PyMuPDF

    pages: List[Page] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            if text:
                pages.append(Page(number=i, text=text))
    return pages


def load_text(text: str) -> List[Page]:
    """Treat pasted text as a single page."""
    text = text.strip()
    return [Page(number=1, text=text)] if text else []


def load_any(name: str, data: bytes) -> List[Page]:
    if name.lower().endswith(".pdf"):
        return load_pdf(data)
    return load_text(data.decode("utf-8", errors="ignore"))
