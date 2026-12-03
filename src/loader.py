"""PDF / text loading with page numbers (so answers can cite pages) and friendly errors."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from .errors import CareerLensError

PAGE_BREAK = "=== PAGE BREAK ==="  # lets .txt resumes have several pages
MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 15


@dataclass
class Page:
    number: int  # 1-based
    text: str


def load_pdf(data: bytes) -> List[Page]:
    """Read a text-based PDF from raw bytes. Scanned PDFs need OCR (not supported yet)."""
    if not data:
        raise CareerLensError("The uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise CareerLensError("This PDF is larger than 10 MB. Please upload a smaller resume.")
    try:
        try:
            import pymupdf as fitz  # PyMuPDF (new import name)
        except ImportError:
            import fitz  # older PyMuPDF versions

        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise CareerLensError(
            "This file could not be read as a PDF. Please upload a valid, non-corrupted PDF."
        ) from None

    pages: List[Page] = []
    with doc:
        if doc.needs_pass:
            raise CareerLensError("This PDF is password-protected. Please upload an unlocked copy.")
        for i, page in enumerate(doc, start=1):
            if i > MAX_PAGES:
                break
            text = page.get_text().strip()
            if text:
                pages.append(Page(number=i, text=text))
    if not pages:
        raise CareerLensError(
            "No text found in this PDF. It may be a scanned image (OCR is not supported yet). "
            "Please upload a text-based PDF or a .txt file."
        )
    return pages


def load_text(text: str) -> List[Page]:
    """Plain text. Use a line '=== PAGE BREAK ===' (or a form feed) to start a new page."""
    parts = re.split(r"^\s*" + re.escape(PAGE_BREAK) + r"\s*$|\f", text, flags=re.MULTILINE)
    pages = [Page(number=i, text=p.strip()) for i, p in enumerate(parts, start=1) if p and p.strip()]
    return pages


def load_any(name: str, data: bytes) -> List[Page]:
    if name.lower().endswith(".pdf"):
        return load_pdf(data)
    pages = load_text(data.decode("utf-8", errors="ignore"))
    if not pages:
        raise CareerLensError("The uploaded file has no readable text.")
    return pages
