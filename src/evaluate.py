"""Retrieval evaluation + ablations. No LLM needed, so it is free and reproducible.

Run:  python -m src.evaluate
Metrics (per config):
  hit@k        - for skills that ARE in the resume: did the top-k chunks contain the evidence?
  notfound_acc - for skills that are NOT in the resume: did we correctly return nothing?
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import pandas as pd

from .chunker import chunk_pages
from .loader import load_text
from .retriever import HybridRetriever


def evaluate(resume_path: str, gold_path: str, k: int = 3,
             sizes=(300, 600, 1000), modes=("dense", "bm25", "hybrid"), min_dense: float = 0.35) -> pd.DataFrame:
    pages = load_text(Path(resume_path).read_text(encoding="utf-8"))
    gold = json.loads(Path(gold_path).read_text(encoding="utf-8"))
    rows = []
    for size in sizes:
        retriever = HybridRetriever(chunk_pages(pages, size, size // 8))
        for mode in modes:
            hits_ok, present_n, nf_ok, absent_n = 0, 0, 0, 0
            for g in gold:
                hits = retriever.search(g["query"], k=k, mode=mode, min_dense=min_dense)
                if g["present"]:
                    present_n += 1
                    hits_ok += any(g["keyword"] in h.chunk.text.lower() for h in hits)
                else:
                    absent_n += 1
                    nf_ok += not any(g["keyword"] in h.chunk.text.lower() for h in hits) and len(hits) == 0
            rows.append({
                "chunk_size": size, "mode": mode,
                f"hit@{k}": round(hits_ok / max(present_n, 1), 2),
                "notfound_acc": round(nf_ok / max(absent_n, 1), 2),
                "chunks": len(retriever.chunks),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", default="eval/sample_resume.txt")
    ap.add_argument("--gold", default="eval/gold.json")
    ap.add_argument("--k", type=int, default=3)
    args = ap.parse_args()
    df = evaluate(args.resume, args.gold, k=args.k)
    print(df.to_markdown(index=False))
    Path("eval/results.md").write_text(df.to_markdown(index=False), encoding="utf-8")
    print("\nSaved eval/results.md  -> paste this table into the README.")
