"""Hybrid retriever: dense (FAISS) + keyword (BM25), fused with Reciprocal Rank Fusion,
optionally re-ranked by a cross-encoder. Heavy libraries are imported lazily."""
from __future__ import annotations

import re
from dataclasses import dataclass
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


@dataclass
class Hit:
    chunk: Chunk
    score: float   # final ranking score
    dense: float   # cosine similarity to the query
    keyword: float  # BM25 score


class HybridRetriever:
    def __init__(
        self,
        chunks: List[Chunk],
        embedder_name: str = DEFAULT_EMBEDDER,
        reranker_name: Optional[str] = None,
    ):
        import faiss
        from rank_bm25 import BM25Okapi
        from sentence_transformers import CrossEncoder, SentenceTransformer

        self.chunks = chunks
        self.embedder = SentenceTransformer(embedder_name)
        vectors = self.embedder.encode(
            [c.text for c in chunks], normalize_embeddings=True, show_progress_bar=False
        ).astype("float32")
        self.vectors = vectors
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        self.bm25 = BM25Okapi([tokenize(c.text) for c in chunks])
        self.reranker = CrossEncoder(reranker_name) if reranker_name else None

    def search(
        self,
        query: str,
        k: int = 3,
        mode: str = "hybrid",  # "dense" | "bm25" | "hybrid"
        min_dense: float = 0.25,
    ) -> List[Hit]:
        """Return up to k relevant chunks. Empty list = 'not found in the document'."""
        if not self.chunks:
            return []
        pool = min(len(self.chunks), max(k * 4, 10))

        q_vec = self.embedder.encode([query], normalize_embeddings=True).astype("float32")
        sims = (self.vectors @ q_vec[0]).astype(float)
        kw_scores = np.asarray(self.bm25.get_scores(tokenize(query)), dtype=float)

        dense_rank = list(np.argsort(-sims)[:pool])
        kw_rank = [i for i in np.argsort(-kw_scores)[:pool] if kw_scores[i] > 0]

        if mode == "dense":
            fused = {int(i): float(sims[i]) for i in dense_rank}
        elif mode == "bm25":
            fused = {int(i): float(kw_scores[i]) for i in kw_rank}
        else:
            fused = rrf([[int(i) for i in dense_rank], [int(i) for i in kw_rank]])

        ranked = sorted(fused, key=fused.get, reverse=True)

        if self.reranker is not None and ranked:
            top = ranked[: max(k * 3, 6)]
            ce = self.reranker.predict([(query, self.chunks[i].text) for i in top])
            ranked = [i for _, i in sorted(zip(ce, top), key=lambda x: -x[0])]

        hits: List[Hit] = []
        for i in ranked:
            relevant = sims[i] >= min_dense or kw_scores[i] > 0
            if mode == "bm25":
                relevant = kw_scores[i] > 0
            if relevant:
                hits.append(Hit(self.chunks[i], fused.get(i, 0.0), float(sims[i]), float(kw_scores[i])))
            if len(hits) == k:
                break
        return hits
