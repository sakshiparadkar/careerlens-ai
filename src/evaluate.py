"""Evaluation on a labelled question set (eval/gold.json). Every number comes from running this code.

  python -m src.evaluate                  retrieval metrics, no API key needed
  python -m src.evaluate --llm            also an end-to-end run through the real AI judge (needs a key)
  python -m src.evaluate --update-readme  paste the results table into README.md

Metrics (k = number of retrieved chunks):
  hit@k              skill IS in the resume: do the top-k chunks contain the evidence?
  page_acc           skill IS in the resume: is the first matching chunk on an expected page?
  retrieval_notfound skill is NOT in the resume: did retrieval correctly return nothing?
  explicit_detect    skill IS written in the resume: does the keyword check find it?
  missing_detect     skill is NOT in the resume: does the keyword check correctly find nothing?
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import pandas as pd

from . import skills
from .chunker import chunk_pages
from .loader import load_text
from .retriever import DEFAULT_EMBEDDER, HybridRetriever

README_START, README_END = "<!-- RESULTS_START -->", "<!-- RESULTS_END -->"


def _any_kw(text: str, keywords: List[str]) -> bool:
    low = text.lower()
    return any(k.lower() in low for k in keywords)


def retrieval_eval(resume_text: str, gold: list, k: int, sizes, modes, min_dense: float, use_dense: bool) -> pd.DataFrame:
    pages = load_text(resume_text)
    rows = []
    for size in sizes:
        chunks = chunk_pages(pages, size, size // 8)
        retriever = HybridRetriever(chunks, embedder_name=DEFAULT_EMBEDDER if use_dense else None)

        present = [g for g in gold if g["present"]]
        absent = [g for g in gold if not g["present"]]
        explicit_items = [g for g in present if g["type"] == "explicit"]
        explicit_detect = sum(
            bool(skills.find_explicit(g["query"], chunks)) for g in explicit_items
        ) / max(len(explicit_items), 1)
        missing_detect = sum(not skills.find_explicit(g["query"], chunks) for g in absent) / max(len(absent), 1)

        for mode in (modes if use_dense else ("bm25",)):
            hit = page_ok = nf_ok = 0
            for g in present:
                hits = retriever.search(g["query"], k=k, mode=mode, min_dense=min_dense)
                match = next((h for h in hits if _any_kw(h.chunk.text, g["keywords"])), None)
                hit += match is not None
                page_ok += match is not None and match.chunk.page in g["pages"]
            for g in absent:
                nf_ok += not retriever.search(g["query"], k=k, mode=mode, min_dense=min_dense)
            rows.append({
                "chunk_size": size, "mode": mode, "chunks": len(chunks),
                f"hit@{k}": round(hit / max(len(present), 1), 2),
                "page_acc": round(page_ok / max(len(present), 1), 2),
                "retrieval_notfound": round(nf_ok / max(len(absent), 1), 2),
                "explicit_detect": round(explicit_detect, 2),
                "missing_detect": round(missing_detect, 2),
            })
    return pd.DataFrame(rows)


def end_to_end_eval(resume_text: str, gold: list, use_dense: bool) -> dict:
    """Run the real analyzer (AI judge + code checks) on every question."""
    from . import analyzer
    from .schemas import Requirement

    pages = load_text(resume_text)
    retriever = HybridRetriever(chunk_pages(pages, 600, 80), embedder_name=DEFAULT_EMBEDDER if use_dense else None)
    full_text = " ".join(" ".join(p.text.split()).lower() for p in pages)
    status_ok = evidence_ok = page_ok = 0
    present_found = 0
    for g in gold:
        m = analyzer.assess_requirement(Requirement(skill=g["query"]), retriever, mode="hybrid")
        predicted_present = m.status != "missing"
        status_ok += predicted_present == g["present"]
        if g["present"] and predicted_present:
            present_found += 1
            evidence_ok += " ".join(m.evidence.split()).lower() in full_text
            page_ok += m.page in g["pages"]
    n_present = sum(g["present"] for g in gold)
    return {
        "questions": len(gold),
        "status_accuracy": round(status_ok / len(gold), 2),
        "evidence_valid": round(evidence_ok / max(present_found, 1), 2),
        "citation_page_correct": round(page_ok / max(present_found, 1), 2),
        "present_found": f"{present_found}/{n_present}",
    }


def to_markdown(results: dict) -> str:
    df = pd.DataFrame(results["retrieval"])
    out = [f"_{results['gold_size']} labelled questions, top-{results['k']} retrieval, "
           f"generated {results['generated_at']}. Dense search: {'on' if results['dense'] else 'OFF (keyword only)'}._", "",
           df.to_markdown(index=False)]
    if results.get("end_to_end"):
        e = results["end_to_end"]
        out += ["", "**End-to-end (AI judge + code checks):** "
                f"status accuracy {e['status_accuracy']:.0%}, evidence quote valid {e['evidence_valid']:.0%}, "
                f"citation page correct {e['citation_page_correct']:.0%} "
                f"(present skills found: {e['present_found']})."]
    return "\n".join(out)


def update_readme(markdown: str, path: str = "README.md") -> bool:
    p = Path(path)
    if not p.exists():
        return False
    text = p.read_text(encoding="utf-8")
    if README_START not in text or README_END not in text:
        return False
    head, rest = text.split(README_START, 1)
    _, tail = rest.split(README_END, 1)
    p.write_text(f"{head}{README_START}\n{markdown}\n{README_END}{tail}", encoding="utf-8")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", default="eval/sample_resume.txt")
    ap.add_argument("--gold", default="eval/gold.json")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--min-dense", type=float, default=0.35)
    ap.add_argument("--no-dense", action="store_true", help="keyword search only (no model download)")
    ap.add_argument("--llm", action="store_true", help="also run the end-to-end AI evaluation")
    ap.add_argument("--update-readme", action="store_true")
    args = ap.parse_args()

    resume_text = Path(args.resume).read_text(encoding="utf-8")
    gold = json.loads(Path(args.gold).read_text(encoding="utf-8"))
    use_dense = not args.no_dense

    df = retrieval_eval(resume_text, gold, args.k, (300, 600, 1000), ("dense", "bm25", "hybrid"),
                        args.min_dense, use_dense)
    results = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "resume": args.resume, "gold_size": len(gold), "k": args.k, "dense": use_dense,
        "retrieval": df.to_dict(orient="records"),
        "end_to_end": end_to_end_eval(resume_text, gold, use_dense) if args.llm else None,
    }
    Path("eval").mkdir(exist_ok=True)
    Path("eval/results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    md = to_markdown(results)
    Path("eval/results.md").write_text(md, encoding="utf-8")
    print(md)
    print("\nSaved eval/results.json and eval/results.md (the app shows them in the Insights tab).")
    if args.update_readme:
        print("README updated." if update_readme(md) else "README markers not found, nothing changed.")


if __name__ == "__main__":
    main()
