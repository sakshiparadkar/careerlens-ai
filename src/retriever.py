"""Hybrid retriever: dense (FAISS) + keyword (BM25), fused with Reciprocal Rank Fusion,
optionally re-ranked by a cross-encoder. Heavy libraries load lazily, and the dense part is
optional (embedder_name=None -> keyword-only), so the app still works if the model can't download."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional

import numpy as np

from .chunker import Chunk

DEFAULT_EMBEDDER = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9+#.]+", text.lower())


def rrf(rankings: List[List[int]], k: int = 60) -> Dict[int, float]:
    """Reciprocal Rank Fusion: combine several ranked lists of chunk ids."""
    scores: Dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return scores


@lru_cache(maxsize=2)
def _load_embedder(name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name)


@lru_cache(maxsize=2)
def _load_reranker(name: str):
    from sentence_transformers import CrossEncoder

    return CrossEncoder(name)


@dataclass
class Hit:
    chunk: Chunk
    score: float    # final ranking score
    dense: float    # cosine similarity to the query (0 if dense search is off)
    keyword: float  # keyword score


class HybridRetriever:
    def __init__(
        self,
        chunks: List[Chunk],
        embedder_name: Optional[str] = DEFAULT_EMBEDDER,
        reranker_name: Optional[str] = None,
    ):
        self.chunks = chunks
        self.bm25 = None
        self._chunk_tokens = [set(tokenize(c.text)) for c in chunks]
        self.embedder = None
        self.vectors = None
        self.index = None
        self.reranker = None
        if not chunks:
            return

        from rank_bm25 import BM25Okapi

        self.bm25 = BM25Okapi([tokenize(c.text) for c in chunks])

        if embedder_name:
            import faiss

            self.embedder = _load_embedder(embedder_name)
            vectors = self.embedder.encode(
                [c.text for c in chunks], normalize_embeddings=True, show_progress_bar=False
            ).astype("float32")
            self.vectors = vectors
            self.index = faiss.IndexFlatIP(vectors.shape[1])
            self.index.add(vectors)
        if reranker_name:
            self.reranker = _load_reranker(reranker_name)

    @property
    def dense_available(self) -> bool:
        return self.embedder is not None

    def _keyword_scores(self, q_tokens: List[str]) -> np.ndarray:
        """BM25 + plain word overlap. The overlap term keeps tiny documents working
        (BM25 gives 0 to a word that appears in exactly half of the chunks)."""
        bm = np.asarray(self.bm25.get_scores(q_tokens), dtype=float)
        q = set(q_tokens)
        if not q:
            return bm
        overlap = np.array([len(q & toks) / len(q) for toks in self._chunk_tokens], dtype=float)
        return bm + overlap

    def search(
        self,
        query: str,
        k: int = 3,
        mode: str = "hybrid",  # "dense" | "bm25" | "hybrid"
        min_dense: float = 0.25,
    ) -> List[Hit]:
        """Return up to k relevant chunks. Empty list = 'not found in the document'."""
        if not self.chunks or not query.strip():
            return []
        if self.embedder is None:
            mode = "bm25"
        pool = min(len(self.chunks), max(k * 4, 10))

        kw = self._keyword_scores(tokenize(query))
        kw_rank = [int(i) for i in np.argsort(-kw)[:pool] if kw[i] > 0]

        sims = None
        dense_rank: List[int] = []
        if mode in ("dense", "hybrid"):
            q_vec = self.embedder.encode([query], normalize_embeddings=True, show_progress_bar=False).astype("float32")
            _, idx = self.index.search(q_vec, pool)  # FAISS nearest-neighbour search
            dense_rank = [int(i) for i in idx[0] if i >= 0]
            sims = self.vectors @ q_vec[0]

        if mode == "dense":
            fused = {i: float(sims[i]) for i in dense_rank}
        elif mode == "bm25":
            fused = {i: float(kw[i]) for i in kw_rank}
        else:
            fused = rrf([dense_rank, kw_rank])

        ranked = sorted(fused, key=fused.get, reverse=True)

        if self.reranker is not None and ranked:
            top = ranked[: max(k * 3, 6)]
            ce = self.reranker.predict([(query, self.chunks[i].text) for i in top])
            ranked = [i for _, i in sorted(zip(ce, top), key=lambda x: -x[0])]

        hits: List[Hit] = []
        for i in ranked:
            d = float(sims[i]) if sims is not None else 0.0
            if mode == "dense":
                relevant = d >= min_dense
            elif mode == "bm25":
                relevant = kw[i] > 0
            else:
                relevant = d >= min_dense or kw[i] > 0
            if relevant:
                hits.append(Hit(self.chunks[i], fused.get(i, 0.0), d, float(kw[i])))
            if len(hits) == k:
                break
        return hits
