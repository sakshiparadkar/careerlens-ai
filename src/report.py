"""Downloadable PDF report (score, readiness, evidence, learning plan, ATS gaps).
Built in memory with ReportLab. Nothing is written to disk."""
from __future__ import annotations

import html
import io
from datetime import date
from typing import List, Optional

from .schemas import LearningPlan, Match
from .scoring import Readiness, ScoreBreakdown


def _t(text) -> str:
    """Make text safe for ReportLab's built-in fonts and for its mini-HTML."""
    clean = str(text or "").encode("cp1252", "replace").decode("cp1252")
    return html.escape(clean)


def build_pdf(
    jd_title: str,
    matches: List[Match],
    bd: ScoreBreakdown,
    rd: Readiness,
    plan: Optional[LearningPlan] = None,
    ats_result=None,
) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    NAVY, TEAL, MUTED = colors.HexColor("#0B2545"), colors.HexColor("#1F8A7E"), colors.HexColor("#5A6B7F")
    STATUS_COLOR = {"matched": "#1F9D6B", "weak": "#B07A00", "missing": "#C8445A"}

    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=NAVY, fontSize=20, alignment=0, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=NAVY, fontSize=13, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=MUTED)
    cell = ParagraphStyle("cell", parent=body, fontSize=8.5, leading=11)
    head = ParagraphStyle("head", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")

    story = [
        Paragraph("CareerLens Analysis Report", h1),
        Paragraph(f"Job: {_t(jd_title or 'Pasted job description')} &nbsp;|&nbsp; {date.today():%d %b %Y}", small),
        Spacer(1, 6),
    ]

    # summary
    summary = Table(
        [[Paragraph(f"<b>{bd.percent}%</b><br/>Fit score", cell),
          Paragraph(f"<b>{bd.must_coverage}%</b><br/>Must-have coverage", cell),
          Paragraph(f"<b>{_t(rd.headline)}</b><br/>Readiness", cell),
          Paragraph(f"<b>{bd.counts['matched']} / {bd.counts['weak']} / {bd.counts['missing']}</b><br/>Matched / Weak / Missing", cell)]],
        colWidths=[42 * mm] * 4,
    )
    summary.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#DCE3EC")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DCE3EC")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F7FA")),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [summary, Spacer(1, 4), Paragraph(_t(bd.explanation), small)]

    # readiness
    story.append(Paragraph("Job readiness", h2))
    story.append(Paragraph(f"<b>{_t(rd.headline)}.</b> {_t(rd.recommendation)}", body))
    for title, items in (("Strengths", rd.strengths), ("Gaps", rd.weaknesses)):
        if items:
            story.append(Paragraph(f"<b>{title}</b>", body))
            story += [Paragraph("&bull; " + _t(i), body) for i in items]

    # skills table
    story.append(Paragraph("Skills and evidence", h2))
    rows = [[Paragraph(h, head) for h in ("Skill", "Priority", "Status", "Evidence type", "Evidence (page)")]]
    for m in matches:
        ev = f"&ldquo;{_t(m.evidence)}&rdquo; (page {m.page})" if m.evidence else "-"
        rows.append([
            Paragraph(_t(m.requirement), cell),
            Paragraph("Must-have" if m.importance == "must" else "Nice-to-have", cell),
            Paragraph(f'<font color="{STATUS_COLOR[m.status]}"><b>{m.status.title()}</b></font>', cell),
            Paragraph(m.evidence_type.title() if m.evidence_type != "none" else "-", cell),
            Paragraph(ev, cell),
        ])
    table = Table(rows, colWidths=[30 * mm, 24 * mm, 20 * mm, 24 * mm, 70 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#DCE3EC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(table)

    # learning plan
    if plan and plan.steps:
        story.append(Paragraph("Learning plan", h2))
        for s in plan.steps:
            story.append(Paragraph(f"<b>{_t(s.skill)}</b>", body))
            story.append(Paragraph(f"Learn: {_t(s.what_to_learn)}", body))
            story.append(Paragraph(f"Mini-project: {_t(s.mini_project)}", body))
            res = "; ".join(_t(r.name) + (f" ({_t(r.url)})" if r.url else "") for r in s.resources)
            if res:
                story.append(Paragraph(f"Resources: {res}", small))
            story.append(Spacer(1, 4))

    # ATS
    if ats_result is not None:
        story.append(Paragraph("ATS keyword check", h2))
        story.append(Paragraph(f"Skill keyword coverage: <b>{ats_result.coverage_percent}%</b>", body))
        missing = [k.keyword for k in ats_result.missing]
        story.append(Paragraph("Missing keywords: " + (_t(", ".join(missing)) if missing else "none"), body))

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Evidence quotes come from the resume text and are checked against it. Skills marked 'Inferred' "
        "are not written by name and are implied by a project description. Verify before you rely on them.", small))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(18 * mm, 10 * mm, "Generated by CareerLens")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                      topMargin=16 * mm, bottomMargin=18 * mm, title="CareerLens Analysis Report").build(
        story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
