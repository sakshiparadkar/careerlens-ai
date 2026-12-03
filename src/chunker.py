"""Split pages into overlapping chunks, keeping the page number on every chunk."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .loader import Page


@dataclass
class Chunk:
    id: int
    text: str
    page: int


def chunk_pages(pages: List[Page], chunk_size: int = 600, overlap: int = 80) -> List[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: List[Chunk] = []
    for page in pages:
        for piece in splitter.split_text(page.text):
            piece = piece.strip()
            if piece:
                chunks.append(Chunk(id=len(chunks), text=piece, page=page.number))
    return chunks
