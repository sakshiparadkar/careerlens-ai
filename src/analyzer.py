"""CareerLens brain. Every judgement is built ONLY from resume text, and checked in code
(quotes must exist in the resume, explicit mentions can't be called 'missing')."""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import List, Tuple

from . import llm, logger, resources, scoring, skills
from .errors import CareerLensError
from .retriever import Hit, HybridRetriever
from .schemas import (LearningPlan, LearningPlanLLM, LearningStep, Match, MatchLLM,
                      Requirement, RequirementList)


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


def _merge_hits(first: List[Hit], second: List[Hit], limit: int) -> List[Hit]:
    seen, merged = set(), []
    for h in first + second:
        if h.chunk.id not in seen:
            seen.add(h.chunk.id)
            merged.append(h)
    return merged[:limit]


# ---------- 1. requirements from a JD ----------

def extract_requirements(jd_text: str, max_items: int = 12) -> List[Requirement]:
    if not jd_text or not jd_text.strip():
        raise CareerLensError("Please paste a job description first.")
    system = (
        "You read a job description and list its key skill/tool/experience requirements. "
        f"Return at most {max_items}. Keep each skill name short (1-4 words). "
        "importance = 'nice' ONLY if the text says plus, preferred, nice to have, bonus or optional "
        "for that item; otherwise 'must'."
    )
    reqs: List[Requirement] = []
    try:
        reqs = llm.complete_structured(system, jd_text[:6000], RequirementList).requirements
    except CareerLensError:
        raise
    if not reqs:  # fall back to the rule-based extractor
        reqs = skills.extract_requirements_rules(jd_text, max_items)
    if not reqs:
        raise CareerLensError(
            "Could not find any skills or requirements in this text. Please paste the full job description."
        )
    return reqs[:max_items]


# ---------- 2. evidence-based match ----------

def assess_requirement(req: Requirement, retriever: HybridRetriever, k: int = 3, mode: str = "hybrid") -> Match:
    start = time.time()
    # Deterministic check first: is the skill literally written in the resume?
    explicit = [Hit(c, 1.0, 0.0, 1.0) for c in skills.find_explicit(req.skill, retriever.chunks)]
    found = retriever.search(req.skill, k=k, mode=mode)
    hits = _merge_hits(explicit, found, limit=k + 2)
    top = max((h.dense for h in hits), default=0.0)

    if not hits:  # nothing relevant retrieved -> honest "not found", no LLM call
        logger.log_query("match", req.skill, 0.0, False, (time.time() - start) * 1000)
        return Match(requirement=req.skill, importance=req.importance, status="missing",
                     evidence_type="none", reason="Not found in resume.")

    system = (
        "You judge whether a resume shows a required skill. Use ONLY the resume excerpts given. "
        "status: 'matched' = the skill is clearly USED in a project, internship or job (with context); "
        "'weak' = only listed in a skills list, mentioned briefly, or only indirectly implied; "
        "'missing' = no evidence. For matched/weak, 'evidence' MUST be an exact, copy-pasted quote "
        "(max 25 words) from the excerpts. Never invent skills, tools, numbers or experience."
    )
    user = f"Requirement: {req.skill}\n\nResume excerpts:\n{format_context(hits)}"
    judged = llm.complete_structured(system, user, MatchLLM)

    status, reason = judged.status, (judged.reason or "").strip()
    evidence, page = "", None
    if status in ("matched", "weak"):
        ok, qpage = quote_in_hits(judged.evidence, hits)
        if ok:
            evidence, page = judged.evidence.strip(), qpage

    if explicit:
        # The skill is literally in the resume, so it can never be 'missing'.
        sentence = skills.best_sentence(req.skill, explicit[0].chunk.text)
        quote_names_skill = bool(evidence) and skills.text_has_skill(evidence, req.skill)
        if not quote_names_skill:
            evidence = sentence or explicit[0].chunk.text[:200]
            page = explicit[0].chunk.page
        if status == "missing":
            status = "weak"
            reason = "The skill is named in your resume, but the AI found little usage context."
    elif status in ("matched", "weak") and not evidence:
        # The AI's quote could not be verified in the resume -> do not trust it.
        status, page = "weak", hits[0].chunk.page
        evidence = hits[0].chunk.text[:200]
        reason = (reason + " (Quote could not be verified; showing the closest resume text.)").strip()

    if status == "missing":
        evidence, page, etype = "", None, "none"
    else:
        etype = "explicit" if skills.text_has_skill(evidence, req.skill) else "inferred"

    logger.log_query("match", req.skill, top, status != "missing", (time.time() - start) * 1000)
    return Match(requirement=req.skill, importance=req.importance, status=status,
                 evidence_type=etype, evidence=evidence, page=page, reason=reason)


def analyze(jd_text: str, retriever: HybridRetriever, mode: str = "hybrid", max_workers: int = 3) -> List[Match]:
    reqs = extract_requirements(jd_text)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(lambda r: assess_requirement(r, retriever, mode=mode), reqs))


def score(matches: List[Match]) -> float:
    """Weighted fit score in percent (see scoring.breakdown for the explanation)."""
    return scoring.breakdown(matches).percent


# ---------- 3. learning plan ----------

def learning_plan(matches: List[Match]) -> LearningPlan:
    gaps = [m for m in matches if m.status != "matched"]
    gaps.sort(key=lambda m: (m.importance != "must", m.status != "missing"))
    names = [m.requirement for m in gaps][:6]
    if not names:
        return LearningPlan(steps=[])
    system = (
        "You are a career coach for a student. For each skill gap give: what_to_learn (2-3 concrete "
        "topics in one line) and mini_project (one project a beginner can finish in 1-3 days using "
        "free public data). Do NOT include links or website names."
    )
    plan = llm.complete_structured(system, "Skill gaps: " + ", ".join(names), LearningPlanLLM)
    return LearningPlan(steps=[
        LearningStep(skill=s.skill, what_to_learn=s.what_to_learn, mini_project=s.mini_project,
                     resources=resources.resources_for(s.skill))
        for s in plan.steps
    ])


# ---------- 4. bullet rewriter (must keep every original fact) ----------

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?%?")


def _numbers(text: str) -> set:
    return {n.rstrip(".,") for n in NUM_RE.findall(text)}


def check_rewrite(original: str, rewritten: str, context: str = "") -> List[str]:
    """Problems with a rewrite: invented numbers, or facts/tools/numbers that were dropped."""
    issues: List[str] = []
    new_nums = _numbers(rewritten) - _numbers(original) - _numbers(context)
    if new_nums:
        issues.append("New numbers were added that are not in your resume: " + ", ".join(sorted(new_nums)))
    lost_nums = _numbers(original) - _numbers(rewritten)
    if lost_nums:
        issues.append("Numbers from your original line were dropped: " + ", ".join(sorted(lost_nums)))
    for skill in skills.extract_skills(original):
        if not skills.text_has_skill(rewritten, skill):
            issues.append(f"The tool/skill '{skill}' from your original line is missing.")
    return issues


@dataclass
class RewriteResult:
    text: str
    hits: List[Hit]
    issues: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


def rewrite_bullet_checked(bullet: str, retriever: HybridRetriever, mode: str = "hybrid") -> RewriteResult:
    if not bullet or not bullet.strip():
        raise CareerLensError("Please paste a resume bullet first.")
    hits = retriever.search(bullet, k=3, mode=mode)
    context = format_context(hits)
    system = (
        "Rewrite the resume bullet to be clear and impact-focused (strong verb, specific tools, outcome). "
        "Keep EVERY fact, number and tool from the original bullet. Use extra facts ONLY from the resume "
        "excerpts. Do NOT invent numbers, tools or results. If a metric is missing, write [add metric]. "
        "Return just the rewritten bullet."
    )
    user = f"Bullet: {bullet}\n\nResume excerpts:\n{context}"
    text = llm.complete(system, user, temperature=0).strip()
    issues = check_rewrite(bullet, text, context)
    if issues:  # one corrective retry
        retry = user + "\n\nYour previous rewrite broke these rules, fix them:\n- " + "\n- ".join(issues)
        text = llm.complete(system, retry, temperature=0).strip()
        issues = check_rewrite(bullet, text, context)
    logger.log_query("rewrite", "bullet rewrite", hits[0].dense if hits else 0.0, bool(hits), 0.0)
    return RewriteResult(text=text, hits=hits, issues=issues)


def rewrite_bullet(bullet: str, retriever: HybridRetriever, mode: str = "hybrid") -> Tuple[str, List[Hit]]:
    result = rewrite_bullet_checked(bullet, retriever, mode)
    return result.text, result.hits


# ---------- 5. interview questions ----------

def interview_questions(jd_text: str, retriever: HybridRetriever, n: int = 8) -> str:
    if not jd_text or not jd_text.strip():
        raise CareerLensError("Please paste a job description first.")
    hits = retriever.search("projects experience internship skills", k=5, mode="bm25")
    if not hits:
        hits = [Hit(c, 0.0, 0.0, 0.0) for c in retriever.chunks[:5]]
    system = (
        f"Create {n} likely interview questions for this job. Base them on BOTH the job description and the "
        "candidate's own projects/experience in the excerpts, so they sound personal. "
        "Number them and add a one-line hint for each."
    )
    return llm.complete(system, f"Job description:\n{jd_text[:4000]}\n\nResume excerpts:\n{format_context(hits)}")
