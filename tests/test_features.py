import json
import re
from pathlib import Path

import pymupdf as fitz
import pytest

from src import ats, compare, evaluate, logger, report, resources, scoring, skills
from src.chunker import chunk_pages
from src.errors import CareerLensError
from src.loader import load_pdf, load_text
from src.retriever import HybridRetriever
from src.schemas import LearningPlan, LearningStep, Match, Resource

RESUME = Path("eval/sample_resume.txt").read_text(encoding="utf-8")
GOLD = json.loads(Path("eval/gold.json").read_text(encoding="utf-8"))
PAGES = load_text(RESUME)
CHUNKS = chunk_pages(PAGES, 600, 80)


def M(skill, status, importance="must", etype=None, page=1, ev="x"):
    etype = etype or ("none" if status == "missing" else "explicit")
    return Match(requirement=skill, importance=importance, status=status, evidence_type=etype,
                 evidence="" if status == "missing" else ev, page=None if status == "missing" else page)


# ---------- gold set ----------

def test_gold_has_30_questions_and_labels_match_the_resume():
    assert len(GOLD) == 30
    assert sum(g["present"] for g in GOLD) == 20
    page_text = {p.number: p.text.lower() for p in PAGES}
    for g in GOLD:
        if g["present"]:
            assert any(any(k in page_text[n] for k in g["keywords"]) for n in g["pages"]), g["query"]
        else:
            assert not any(re.search(r"(?<![a-z0-9])" + re.escape(k.strip()) + r"(?![a-z0-9])", page_text[n])
                           for k in g["keywords"] for n in page_text), g["query"]


# ---------- skills helpers ----------

def test_explicit_detection_uses_whole_words():
    assert skills.find_explicit("Java", CHUNKS) == []               # JavaScript must not count
    assert skills.find_explicit("JavaScript", CHUNKS)
    assert skills.text_has_skill("used GitHub daily", "Git")
    assert "tableau" in skills.terms_for("Power BI or Tableau") and "power bi" in skills.terms_for("Power BI or Tableau")


def test_rules_split_must_and_nice():
    reqs = {r.skill: r.importance for r in skills.extract_requirements_rules(
        "Strong SQL required.\nExperience with Tableau is a plus.\nAWS is preferred. Python needed.")}
    assert reqs["SQL"] == "must" and reqs["Python"] == "must"
    assert reqs["Tableau"] == "nice" and reqs["Cloud"] == "nice"


# ---------- retriever (keyword-only, no model needed) ----------

def test_keyword_retriever_finds_page_and_returns_nothing_for_unknown():
    r = HybridRetriever(CHUNKS, embedder_name=None)
    assert not r.dense_available
    assert r.search("SQL")[0].chunk.page == 1
    assert r.search("Kubernetes") == []


# ---------- scoring and readiness ----------

def test_score_weights_must_have_double():
    bd = scoring.breakdown([M("SQL", "matched"), M("Python", "missing"), M("Git", "weak", "nice")])
    assert bd.earned == 2.5 and bd.possible == 5.0 and bd.percent == 50.0
    assert bd.must_coverage == 50.0
    assert "2.5 / 5" in bd.explanation


def test_readiness_levels():
    strong = [M("SQL", "matched"), M("Python", "matched"), M("Git", "matched", "nice")]
    assert scoring.readiness(strong).level == "strong"
    moderate = [M("SQL", "matched"), M("Python", "matched"), M("Tableau", "missing"), M("Git", "weak", "nice")]
    assert scoring.readiness(moderate).level == "moderate"
    weak = [M("SQL", "missing"), M("Python", "missing"), M("Tableau", "missing"), M("Git", "matched", "nice")]
    rd = scoring.readiness(weak)
    assert rd.level == "weak" and "SQL" in rd.recommendation
    assert scoring.readiness([]).level == "weak"


# ---------- ATS ----------

def test_ats_finds_missing_keywords_and_never_says_to_fake_them():
    jd = "Need SQL and Python. Tableau required. Docker is a plus. Apache Spark knowledge is a plus."
    result = ats.check(jd, RESUME)
    missing = {k.keyword for k in result.missing}
    found = {k.keyword for k in result.found}
    assert {"SQL", "Python"} <= found and {"Tableau"} <= missing
    assert 0 < result.coverage_percent < 100
    assert result.suggestions and all("learn it first" in s for s in result.suggestions)


def test_ats_rejects_empty_input():
    with pytest.raises(CareerLensError):
        ats.check("  ", RESUME)


# ---------- job comparison ----------

def test_compare_ranks_best_match_first():
    raw = ("Data Analyst\nNeed SQL, Python and Power BI.\n---\n"
           "Cloud Engineer\nNeed AWS, Azure and Tableau required.\n---\n"
           "Chef\nCooking skills only")
    results = compare.compare_jobs(raw, CHUNKS)
    assert [r.title for r in results][0] == "Data Analyst"
    assert results[0].percent == 100.0 and results[0].missing_must == []
    cloud = next(r for r in results if r.title == "Cloud Engineer")
    assert "Tableau" in cloud.missing_must or "Cloud" in cloud.missing_must
    assert any(r.note for r in results if r.title == "Chef")


def test_compare_needs_input():
    with pytest.raises(CareerLensError):
        compare.compare_jobs("   ", CHUNKS)


# ---------- PDF report ----------

def test_pdf_report_contains_the_analysis():
    matches = [M("SQL", "matched", ev="Wrote SQL queries"), M("Tableau", "missing", "nice"),
               M("Excel", "weak", ev="Excel “pivot” tables – weekly")]
    bd = scoring.breakdown(matches)
    plan = LearningPlan(steps=[LearningStep(skill="Tableau", what_to_learn="basics", mini_project="a dashboard",
                                            resources=[Resource(name="Tableau free training", url="https://www.tableau.com/learn/training")])])
    pdf = report.build_pdf("Data Analyst", matches, bd, scoring.readiness(matches, bd), plan, ats.check("Need SQL and Tableau", RESUME))
    assert pdf[:4] == b"%PDF"
    text = "".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))
    for needle in ("CareerLens Analysis Report", "SQL", "Tableau", "Learning plan", "ATS keyword check", f"{bd.percent}%"):
        assert needle in text


# ---------- loading / errors ----------

def test_invalid_and_empty_pdfs_give_friendly_errors():
    with pytest.raises(CareerLensError):
        load_pdf(b"this is not a pdf")
    with pytest.raises(CareerLensError):
        load_pdf(b"")
    blank = fitz.open()
    blank.new_page()
    with pytest.raises(CareerLensError, match="scanned"):
        load_pdf(blank.tobytes())


def test_valid_pdf_keeps_page_numbers():
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Page one SQL")
    doc.new_page().insert_text((72, 72), "Page two Python")
    pages = load_pdf(doc.tobytes())
    assert [(p.number, "SQL" in p.text) for p in pages] == [(1, True), (2, False)]


# ---------- resources / logger / evaluation ----------

def test_resources_are_curated_or_a_search_hint():
    assert resources.resources_for("Power BI")[0].url.startswith("https://")
    hint = resources.resources_for("Quantum Knitting")
    assert len(hint) == 1 and hint[0].url is None


def test_delete_data_clears_the_log(tmp_path, monkeypatch):
    monkeypatch.setattr(logger, "DB_PATH", tmp_path / "u.db")
    logger.log_query("match", "SQL", 0.5, True, 12.0)
    assert len(logger.read_log()) == 1
    logger.clear_log()
    assert len(logger.read_log()) == 0


def test_log_never_stores_long_text(tmp_path, monkeypatch):
    monkeypatch.setattr(logger, "DB_PATH", tmp_path / "u.db")
    logger.log_query("match", "x" * 1000, 0.5, True, 1.0)
    assert len(logger.read_log().iloc[0]["query"]) == 120


def test_keyword_only_evaluation_runs_and_checks_are_sound():
    df = evaluate.retrieval_eval(RESUME, GOLD, k=3, sizes=(300, 600), modes=("bm25",), min_dense=0.35, use_dense=False)
    assert len(df) == 2
    assert df["explicit_detect"].eq(1.0).all() and df["missing_detect"].eq(1.0).all()
    assert df["hit@3"].between(0, 1).all() and df["page_acc"].between(0, 1).all()


def test_update_readme_replaces_only_the_marked_block(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("intro\n<!-- RESULTS_START -->\nold\n<!-- RESULTS_END -->\noutro", encoding="utf-8")
    assert evaluate.update_readme("NEW TABLE", str(readme))
    assert readme.read_text(encoding="utf-8") == "intro\n<!-- RESULTS_START -->\nNEW TABLE\n<!-- RESULTS_END -->\noutro"
    assert not evaluate.update_readme("x", str(tmp_path / "missing.md"))
