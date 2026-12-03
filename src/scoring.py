"""Transparent scoring + job-readiness rules. No LLM here, so every number can be explained."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .schemas import Match

WEIGHTS = {"must": 2.0, "nice": 1.0}                         # must-have counts double
POINTS = {"matched": 1.0, "weak": 0.5, "missing": 0.0}

STRONG_MIN = 75.0   # score needed for "strong" (and no missing must-have)
WEAK_MAX = 50.0     # below this score -> "weak"
WEAK_MISSING_MUST = 3  # or this many missing must-haves -> "weak"


@dataclass
class ScoreBreakdown:
    percent: float
    earned: float
    possible: float
    must_coverage: float          # % of must-have points earned (0 if there are no must-haves)
    counts: Dict[str, int]
    rows: List[dict] = field(default_factory=list)
    explanation: str = ""


def breakdown(matches: List[Match]) -> ScoreBreakdown:
    rows, earned, possible = [], 0.0, 0.0
    must_pts, must_n = 0.0, 0
    counts = {"matched": 0, "weak": 0, "missing": 0}
    for m in matches:
        weight, pts = WEIGHTS[m.importance], POINTS[m.status]
        rows.append({
            "Skill": m.requirement,
            "Priority": "Must-have" if m.importance == "must" else "Nice-to-have",
            "Status": m.status.title(),
            "Weight": weight,
            "Points": pts,
            "Earned": pts * weight,
        })
        earned += pts * weight
        possible += weight
        counts[m.status] += 1
        if m.importance == "must":
            must_pts += pts
            must_n += 1
    percent = round(100 * earned / possible, 1) if possible else 0.0
    must_cov = round(100 * must_pts / must_n, 1) if must_n else 0.0
    explanation = (
        "Every requirement earns points: Matched = 1, Weak = 0.5, Missing = 0. "
        "Must-have requirements count double (weight 2), nice-to-have count once (weight 1). "
        f"Score = points earned / points possible = {earned:g} / {possible:g} = {percent}%."
        if possible else "No requirements were analysed yet."
    )
    return ScoreBreakdown(percent, earned, possible, must_cov, counts, rows, explanation)


@dataclass
class Readiness:
    level: str                    # strong | moderate | weak
    headline: str
    strengths: List[str]
    weaknesses: List[str]
    recommendation: str
    rule: str


RULE_TEXT = (
    f"Strong: score >= {STRONG_MIN:g}% and no missing must-have. "
    f"Weak: score < {WEAK_MAX:g}% or {WEAK_MISSING_MUST}+ missing must-haves. Moderate: everything in between."
)


def readiness(matches: List[Match], bd: ScoreBreakdown | None = None) -> Readiness:
    bd = bd or breakdown(matches)
    if not matches:
        return Readiness("weak", "No requirements to evaluate", [], [],
                         "Paste a job description that lists its requirements.", RULE_TEXT)

    missing_must = [m for m in matches if m.status == "missing" and m.importance == "must"]
    weak = [m for m in matches if m.status == "weak"]
    strong_hits = [m for m in matches if m.status == "matched"]

    if bd.percent >= STRONG_MIN and not missing_must:
        level, headline = "strong", "Strong fit"
    elif bd.percent < WEAK_MAX or len(missing_must) >= WEAK_MISSING_MUST:
        level, headline = "weak", "Weak fit (right now)"
    else:
        level, headline = "moderate", "Moderate fit"

    strengths = [
        f"{m.requirement}: {m.evidence_type} evidence (page {m.page})"
        for m in strong_hits if m.importance == "must"
    ][:6] or [f"{m.requirement}: {m.evidence_type} evidence (page {m.page})" for m in strong_hits][:6]
    weaknesses = (
        [f"{m.requirement} (must-have) was not found in your resume" for m in missing_must]
        + [f"{m.requirement}: only limited evidence" for m in weak]
        + [f"{m.requirement} (nice-to-have) was not found" for m in matches
           if m.status == "missing" and m.importance == "nice"]
    )[:8]

    gaps = [m.requirement for m in missing_must] or [m.requirement for m in weak]
    top = ", ".join(gaps[:3]) if gaps else "the details in the job description"
    if level == "strong":
        rec = (f"Apply now. Put your strongest evidence near the top of the resume "
               f"and mirror the job's wording for skills you really have.")
    elif level == "moderate":
        rec = (f"Worth applying. Before you do, strengthen: {top}. Add one small project or "
               f"clearer bullet for each, but only for skills you can truthfully claim.")
    else:
        rec = (f"Build the must-haves first: {top}. A 3 to 4 week plan with one mini-project per "
               f"skill, then run this analysis again.")
    return Readiness(level, headline, strengths, weaknesses, rec, RULE_TEXT)
