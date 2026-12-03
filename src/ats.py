"""ATS keyword checker: which important job-description keywords are missing from the resume?
Rule-based (no AI), so the result is repeatable. Suggestions never tell you to fake a skill."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import List

from . import skills as sk
from .errors import CareerLensError

FILLER = set("""
the and for with you your our are will have has this that from their they them who what when where which
experience experienced skills skill ability able strong good great excellent knowledge required requirements
requirement responsibilities responsibility looking role roles job work working works team teams company
candidate candidates join years year plus preferred must should including include using use used etc well
across within into about over other such also more most than then these those through while both each any
all can may one two new help support based like need needs needed ensure understanding understand business
data analyst analysis analytics
""".split())

GENERAL_TIPS = [
    "Use the same spelling as the job description (for example 'Power BI', not 'PowerBI').",
    "Put keywords you really have in your Skills section and in the project or internship bullet where you used them.",
    "Many ATS tools read plain text best: avoid tables, text boxes and images for important content.",
]


@dataclass
class ATSKeyword:
    keyword: str
    kind: str        # "skill" (from the skill list) or "term" (frequent word in the JD)
    importance: str  # "must" | "nice"
    found: bool


@dataclass
class ATSResult:
    keywords: List[ATSKeyword]
    coverage_percent: float
    suggestions: List[str]

    @property
    def found(self) -> List[ATSKeyword]:
        return [k for k in self.keywords if k.found]

    @property
    def missing(self) -> List[ATSKeyword]:
        return [k for k in self.keywords if not k.found]


def _other_terms(jd: str, covered: set, limit: int = 8) -> List[str]:
    words = re.findall(r"[a-z][a-z+#-]{3,}", jd.lower())
    counts = Counter(w for w in words if w not in FILLER)
    return [w for w, c in counts.most_common(40) if c >= 2 and w not in covered][:limit]


def check(jd: str, resume_text: str) -> ATSResult:
    if not jd or not jd.strip():
        raise CareerLensError("Please paste a job description first.")
    if not resume_text or not resume_text.strip():
        raise CareerLensError("The resume has no text to check.")
    resume_low = resume_text.lower()

    keywords: List[ATSKeyword] = []
    covered: set = set()
    for req in sk.extract_requirements_rules(jd, max_items=25):
        terms = sk.terms_for(req.skill)
        covered.update(terms)
        keywords.append(ATSKeyword(req.skill, "skill", req.importance,
                                   any(sk.contains_term(resume_low, t) for t in terms)))
    for word in _other_terms(jd, covered):
        keywords.append(ATSKeyword(word, "term", "nice", sk.contains_term(resume_low, word)))

    skill_kw = [k for k in keywords if k.kind == "skill"]
    coverage = round(100 * sum(k.found for k in skill_kw) / len(skill_kw), 1) if skill_kw else 0.0

    missing_skills = sorted((k for k in skill_kw if not k.found), key=lambda k: k.importance != "must")
    suggestions = [
        f"{k.keyword} ({'must-have' if k.importance == 'must' else 'nice-to-have'}): if you have really used it, "
        f"name it in your Skills section and in the bullet where you used it. If not, learn it first "
        f"(see the learning plan) instead of listing it just to pass a filter."
        for k in missing_skills[:8]
    ]
    return ATSResult(keywords, coverage, suggestions)
