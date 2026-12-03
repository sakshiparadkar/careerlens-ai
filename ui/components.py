"""Small HTML builders for the dashboard. They only turn data into markup (always HTML-escaped)."""
from __future__ import annotations

import html
from typing import Iterable

ICONS = {"matched": "✅", "weak": "🟡", "missing": "❌"}


def _e(value) -> str:
    return html.escape(str(value))


FEATURES = [
    ("✅", "Evidence-based", "Every skill is backed by a quote and page from your resume."),
    ("🎯", "Skill gap", "Matched, weak and missing skills with a clear, explained score."),
    ("🧠", "Learning plan", "Mini-projects and free resources for each gap."),
    ("📄", "PDF report", "Download your complete analysis in one click."),
]


def hero() -> str:
    boxes = "".join(
        f'<div class="feature"><div class="f-title">{icon} {_e(title)}</div><div class="f-text">{_e(text)}</div></div>'
        for icon, title, text in FEATURES
    )
    return (
        '<div class="hero"><h1>🔎 CareerLens</h1>'
        "<p>Stop guessing why you get rejected. See which skills you have, which you don't, "
        "and what to learn next, with proof from your own resume.</p></div>"
        f'<div class="features">{boxes}</div>'
    )


def step(number: int, title: str) -> str:
    return f'<div class="step"><b>{number}</b>{_e(title)}</div>'


def metric(label: str, value, sub: str = "", tone: str = "") -> str:
    return (f'<div class="metric {tone}"><div class="m-label">{_e(label)}</div>'
            f'<div class="m-value">{_e(value)}</div><div class="m-sub">{_e(sub)}</div></div>')


def banner(level: str, title: str, text: str) -> str:
    return f'<div class="banner {level}"><div class="b-title">{_e(title)}</div><div class="b-text">{_e(text)}</div></div>'


def chips(items: Iterable[str], kind: str = "") -> str:
    return "".join(f'<span class="chip {kind}">{_e(i)}</span>' for i in items)


def skill_card(m) -> str:
    badges = f'<span class="badge {m.importance}">{"Must-have" if m.importance == "must" else "Nice-to-have"}</span>'
    if m.evidence_type != "none":
        badges += f'<span class="badge {m.evidence_type}">{m.evidence_type.title()}</span>'
    body = ""
    if m.evidence:
        body += f'<div class="ev">“{_e(m.evidence)}”<span class="pg">page {_e(m.page)}</span></div>'
    if m.evidence_type == "inferred":
        body += '<div class="note">Inferred from a project description: the skill name is not written in your resume.</div>'
    if m.reason:
        body += f'<div class="why">{_e(m.reason)}</div>'
    return (f'<div class="skill {m.status}"><div class="skill-head">{ICONS[m.status]} '
            f'<span class="skill-name">{_e(m.requirement)}</span>{badges}</div>{body}</div>')
