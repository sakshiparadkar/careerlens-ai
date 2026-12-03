"""Multi-JD analytics: no LLM here, just fast, explainable keyword extraction + counting."""
from __future__ import annotations

import re
from collections import Counter
from typing import Dict, Iterable, List

import pandas as pd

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


def _contains(text: str, term: str) -> bool:
    pattern = term if "\\" in term else r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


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
