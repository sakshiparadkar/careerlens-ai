"""Compare several job descriptions against one resume and rank them.
Keyword-based on purpose: it is instant, free and needs no AI, so you can compare many jobs."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from . import scoring, skills
from .errors import CareerLensError
from .schemas import Match


@dataclass
class JobResult:
    title: str
    percent: float
    must_coverage: float
    matched: int
    total: int
    missing_must: List[str]
    missing_nice: List[str]
    matches: List[Match] = field(default_factory=list)
    note: str = ""


def split_titled_jds(raw: str) -> List[tuple]:
    """[(title, text)] - the title is the first line of each JD (JDs are separated by a line of ---)."""
    out = []
    for i, text in enumerate(skills.split_jds(raw), start=1):
        first = text.strip().splitlines()[0].strip().rstrip(":")
        title = first if 0 < len(first) <= 70 else f"Job {i}"
        out.append((title, text))
    return out


def compare_jobs(raw: str, chunks) -> List[JobResult]:
    jobs = split_titled_jds(raw)
    if not jobs:
        raise CareerLensError("Please paste at least one job description.")
    results: List[JobResult] = []
    for title, text in jobs:
        reqs = skills.extract_requirements_rules(text)
        if not reqs:
            results.append(JobResult(title, 0.0, 0.0, 0, 0, [], [],
                                     note="No known skills were detected in this job description."))
            continue
        matches: List[Match] = []
        for req in reqs:
            found = skills.find_explicit(req.skill, chunks)
            if found:
                quote = skills.best_sentence(req.skill, found[0].text) or found[0].text[:200]
                matches.append(Match(requirement=req.skill, importance=req.importance, status="matched",
                                     evidence_type="explicit", evidence=quote, page=found[0].page))
            else:
                matches.append(Match(requirement=req.skill, importance=req.importance, status="missing",
                                     reason="Not found in resume."))
        bd = scoring.breakdown(matches)
        results.append(JobResult(
            title=title, percent=bd.percent, must_coverage=bd.must_coverage,
            matched=bd.counts["matched"], total=len(matches),
            missing_must=[m.requirement for m in matches if m.status == "missing" and m.importance == "must"],
            missing_nice=[m.requirement for m in matches if m.status == "missing" and m.importance == "nice"],
            matches=matches,
        ))
    results.sort(key=lambda r: (r.percent, r.must_coverage), reverse=True)
    return results
