"""Skill vocabulary + rule-based helpers (no LLM needed): explicit-skill detection,
JD requirement rules (must-have vs nice-to-have) and multi-JD statistics."""
from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd

from .schemas import Requirement

# Edit freely: add the skills you care about.
SKILL_VOCAB: Dict[str, List[str]] = {
    "SQL": ["sql", "mysql", "postgresql", "t-sql"],
    "Python": ["python"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["excel", "advanced excel"],
    "Statistics": ["statistics", "statistical"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn"],
    "DAX": ["dax"],
    "ETL": ["etl", "data pipeline"],
    "Data Visualization": ["data visualization", "data visualisation", "dashboard"],
    "A/B Testing": ["a/b test", "ab testing", "experimentation"],
    "Jira": ["jira"],
    "Stakeholder Management": ["stakeholder"],
    "Communication": ["communication", "presentation skills"],
    "Requirement Gathering": ["requirement gathering", "requirements gathering", "brd", "user stories"],
    "Cloud": ["aws", "azure", "gcp", "google cloud"],
    "Git": ["git", "github"],
    "R": [r"r programming", r"\br\b language"],
}

# Words that mark a requirement as optional ("... is a plus", "preferred", ...)
NICE_WORDS = re.compile(
    r"\b(plus|preferred|nice to have|good to have|bonus|desirable|advantage|optional)\b", re.I
)


def _contains(text: str, term: str) -> bool:
    """Whole-word match on lower-case text (so 'java' does not match 'javascript')."""
    pattern = term if "\\" in term else r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


def contains_term(text_lower: str, term: str) -> bool:
    return _contains(text_lower, term)


def extract_skills(text: str, vocab: Dict[str, List[str]] = SKILL_VOCAB) -> List[str]:
    text = text.lower()
    return [skill for skill, terms in vocab.items() if any(_contains(text, t) for t in terms)]


def skill_frequency(jds: Iterable[str], vocab: Dict[str, List[str]] = SKILL_VOCAB) -> pd.DataFrame:
    """In what % of the job descriptions does each skill appear?"""
    jds = [j for j in jds if j and j.strip()]
    counter: Counter = Counter()
    for jd in jds:
        counter.update(set(extract_skills(jd, vocab)))
    rows = [
        {"skill": s, "jd_count": c, "percent": round(100 * c / len(jds), 1)}
        for s, c in counter.most_common()
    ] if jds else []
    return pd.DataFrame(rows, columns=["skill", "jd_count", "percent"])


def split_jds(raw: str) -> List[str]:
    """Pasted JDs separated by a line containing only '---'."""
    return [p.strip() for p in re.split(r"^\s*---+\s*$", raw, flags=re.MULTILINE) if p.strip()]


# ---------- explicit-skill detection ----------

@lru_cache(maxsize=512)
def terms_for(skill: str) -> Tuple[str, ...]:
    """All spellings that count as an explicit mention of this skill."""
    base = re.sub(r"\(.*?\)", " ", skill).strip().lower()
    parts = [p.strip() for p in re.split(r"\s+or\s+|,", base) if p.strip()] or [base]
    terms = set(parts)
    for key, aliases in SKILL_VOCAB.items():
        names = {key.lower(), *(a.lower() for a in aliases)}
        if any(p in names for p in parts):
            terms |= names
    return tuple(sorted(t for t in terms if len(t) > 1))


def text_has_skill(text: str, skill: str) -> bool:
    low = text.lower()
    return any(_contains(low, t) for t in terms_for(skill))


def find_explicit(skill: str, chunks) -> list:
    """Chunks whose text literally names the skill (or a known alias)."""
    return [c for c in chunks if text_has_skill(c.text, skill)]


def best_sentence(skill: str, text: str, max_len: int = 240) -> Optional[str]:
    """First line/sentence of `text` that names the skill (an exact substring of the text)."""
    for line in re.split(r"\n|(?<=[.!?])\s+", text):
        line = line.strip(" -•*\t")
        if line and text_has_skill(line, skill):
            return line[:max_len]
    return None


# ---------- rule-based requirements (fast, free, no LLM) ----------

def extract_requirements_rules(jd: str, max_items: int = 15) -> List[Requirement]:
    """Known skills in a JD, marked must-have or nice-to-have from the sentence they appear in."""
    importance: Dict[str, str] = {}
    for sentence in re.split(r"[\n.;•]+", jd):
        nice = bool(NICE_WORDS.search(sentence))
        for skill in extract_skills(sentence):
            if skill not in importance:
                importance[skill] = "nice" if nice else "must"
            elif not nice:
                importance[skill] = "must"
    return [Requirement(skill=s, importance=i) for s, i in list(importance.items())[:max_items]]
