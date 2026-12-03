"""CareerLens brain: every answer is built ONLY from retrieved resume chunks."""
from __future__ import annotations

import re
import time
from typing import List, Tuple

from . import llm, logger
from .retriever import Hit, HybridRetriever
from .schemas import LearningPlan, Match, Requirement, RequirementList


# ---------- helpers ----------

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def quote_in_hits(quote: str, hits: List[Hit]) -> Tuple[bool, int | None]:
    """Groundedness check: is the quoted evidence really inside a retrieved chunk?"""
    q = _norm(quote)
    if not q:
        return False, None
    for h in hits:
        if q in _norm(h.chunk.text):
            return True, h.chunk.page
    return False, None


def format_context(hits: List[Hit]) -> str:
    return "\n\n".join(f"[Page {h.chunk.page}] {h.chunk.text}" for h in hits)


# ---------- 1. requirements from a JD ----------

def extract_requirements(jd_text: str, max_items: int = 12) -> List[Requirement]:
    system = (
        "You read a job description and list its key skill/tool/experience requirements. "
        f"Return at most {max_items}. Keep each skill name short (1-4 words). "
        "Use importance 'must' for required items and 'nice' for preferred/optional ones."
    )
    return llm.complete_structured(system, jd_text[:6000], RequirementList).requirements


# ---------- 2. evidence-based match ----------

def assess_requirement(req: Requirement, retriever: HybridRetriever, k: int = 3, mode: str = "hybrid") -> Match:
    start = time.time()
    hits = retriever.search(req.skill, k=k, mode=mode)
    top = hits[0].dense if hits else 0.0

    if not hits:  # nothing relevant retrieved -> honest "not found", no LLM call
        logger.log_query("match", req.skill, top, False, (time.time() - start) * 1000)
        return Match(requirement=req.skill, status="missing", reason="Not found in resume.")

    system = (
        "You judge whether a resume shows a required skill. Use ONLY the resume excerpts given. "
        "status: 'matched' = clear direct evidence, 'weak' = only indirect/limited evidence, "
        "'missing' = no evidence. For matched/weak, 'evidence' MUST be an exact, copy-pasted quote "
        "(max 25 words) from the excerpts. Never invent experience."
    )
    user = f"Requirement: {req.skill}\n\nResume excerpts:\n{format_context(hits)}"
    match = llm.complete_structured(system, user, Match)
    match.requirement = req.skill

    if match.status in ("matched", "weak"):
        ok, page = quote_in_hits(match.evidence, hits)
        if ok:
            match.page = page
        else:  # the model's quote isn't in the resume -> don't trust it
            match.status, match.page = "weak", hits[0].chunk.page
            match.evidence = hits[0].chunk.text[:200]
            match.reason = (match.reason + " (Quote could not be verified; showing closest resume text.)").strip()
    else:
        match.evidence, match.page = "", None

    logger.log_query("match", req.skill, top, match.status != "missing", (time.time() - start) * 1000)
    return match


def analyze(jd_text: str, retriever: HybridRetriever, mode: str = "hybrid") -> List[Match]:
    return [assess_requirement(r, retriever, mode=mode) for r in extract_requirements(jd_text)]


def score(matches: List[Match]) -> float:
    """Simple transparent score: matched=1, weak=0.5, missing=0."""
    if not matches:
        return 0.0
    pts = {"matched": 1.0, "weak": 0.5, "missing": 0.0}
    return round(100 * sum(pts[m.status] for m in matches) / len(matches), 1)


# ---------- 3. learning plan ----------

def learning_plan(matches: List[Match]) -> LearningPlan:
    gaps = [m.requirement for m in matches if m.status != "matched"]
    if not gaps:
        return LearningPlan(steps=[])
    system = (
        "You are a career coach for a student. For each skill gap give: what to learn (one short line) "
        "and one small, realistic portfolio mini-project. Keep it beginner-friendly."
    )
    return llm.complete_structured(system, "Skill gaps: " + ", ".join(gaps), LearningPlan)


# ---------- 4. chat with resume ----------

def chat(question: str, retriever: HybridRetriever, mode: str = "hybrid") -> Tuple[str, List[Hit]]:
    start = time.time()
    hits = retriever.search(question, k=4, mode=mode)
    if not hits:
        logger.log_query("chat", question, 0.0, False, (time.time() - start) * 1000)
        return "Not found in the resume.", []
    system = (
        "Answer the question using ONLY the resume excerpts. If the excerpts do not contain the answer, "
        "reply exactly: Not found in the resume. Mention page numbers like (Page 1)."
    )
    answer = llm.complete(system, f"Question: {question}\n\nResume excerpts:\n{format_context(hits)}")
    logger.log_query("chat", question, hits[0].dense, "not found" not in answer.lower(), (time.time() - start) * 1000)
    return answer, hits


# ---------- 5. bullet rewriter ----------

def rewrite_bullet(bullet: str, retriever: HybridRetriever, mode: str = "hybrid") -> Tuple[str, List[Hit]]:
    hits = retriever.search(bullet, k=3, mode=mode)
    system = (
        "Rewrite the resume bullet to be clear and impact-focused (strong verb, specific tools, outcome). "
        "Use ONLY facts present in the bullet or the resume excerpts. Do NOT invent numbers, tools or results. "
        "If a metric is missing, write [add metric] as a placeholder. Return just the rewritten bullet."
    )
    out = llm.complete(system, f"Bullet: {bullet}\n\nResume excerpts:\n{format_context(hits)}")
    logger.log_query("rewrite", bullet, hits[0].dense if hits else 0.0, bool(hits), 0.0)
    return out.strip(), hits


# ---------- 6. interview questions ----------

def interview_questions(jd_text: str, retriever: HybridRetriever, n: int = 8) -> str:
    hits = retriever.search("projects experience internship skills", k=5, mode="dense", min_dense=0.0)
    system = (
        f"Create {n} likely interview questions for this job. Base them on BOTH the job description and the "
        "candidate's own projects/experience in the excerpts, so they sound personal. "
        "Number them and add a one-line hint for each."
    )
    return llm.complete(system, f"Job description:\n{jd_text[:4000]}\n\nResume excerpts:\n{format_context(hits)}")
