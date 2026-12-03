"""Analyzer tests with a fake AI, so they run offline and prove the safety checks work."""
from pathlib import Path

import pytest

from src import analyzer, logger
from src.chunker import chunk_pages
from src.errors import CareerLensError
from src.loader import load_text
from src.retriever import Hit, HybridRetriever
from src.schemas import (LearningPlanLLM, LearningStepLLM, MatchLLM, Requirement, RequirementList)

RESUME = Path("eval/sample_resume.txt").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def _tmp_log(tmp_path, monkeypatch):
    monkeypatch.setattr(logger, "DB_PATH", tmp_path / "usage.db")


@pytest.fixture(scope="module")
def retriever():
    return HybridRetriever(chunk_pages(load_text(RESUME), 600, 80), embedder_name=None)


def fake_judge(monkeypatch, **fields):
    calls = []

    def fake(system, user, schema, retries=2):
        calls.append(schema)
        if schema is MatchLLM:
            return MatchLLM(requirement="x", **fields)
        raise AssertionError(f"unexpected schema {schema}")

    monkeypatch.setattr(analyzer.llm, "complete_structured", fake)
    return calls


def test_no_evidence_means_missing_without_calling_the_ai(retriever, monkeypatch):
    calls = fake_judge(monkeypatch, status="matched", evidence="made up")
    m = analyzer.assess_requirement(Requirement(skill="Kubernetes"), retriever)
    assert m.status == "missing" and m.evidence_type == "none" and m.page is None
    assert calls == []


def test_fabricated_quote_is_replaced_by_real_resume_text(retriever, monkeypatch):
    fake_judge(monkeypatch, status="matched", evidence="Led a team of 50 Python engineers")
    m = analyzer.assess_requirement(Requirement(skill="Python"), retriever)
    assert m.status != "missing"
    assert "50 Python engineers" not in m.evidence
    assert m.evidence_type == "explicit" and "python" in m.evidence.lower()
    assert " ".join(m.evidence.split()).lower() in " ".join(RESUME.split()).lower()


def test_skill_written_in_resume_can_never_be_missing(retriever, monkeypatch):
    fake_judge(monkeypatch, status="missing", evidence="")
    m = analyzer.assess_requirement(Requirement(skill="SQL"), retriever)
    assert m.status == "weak" and m.evidence_type == "explicit" and m.page == 1


def test_verified_quote_is_kept_with_correct_page(retriever, monkeypatch):
    quote = "Wrote SQL queries (joins, window functions) on an employee database"
    fake_judge(monkeypatch, status="matched", evidence=quote)
    m = analyzer.assess_requirement(Requirement(skill="SQL"), retriever)
    assert m.status == "matched" and m.evidence == quote and m.page == 1


def test_inferred_skill_is_labelled_inferred(retriever, monkeypatch):
    chunk = next(c for c in retriever.chunks if "presented weekly" in c.text)
    monkeypatch.setattr(retriever, "search", lambda *a, **k: [Hit(chunk, 1.0, 0.5, 1.0)])
    fake_judge(monkeypatch, status="matched",
               evidence="Tracked tasks in Jira and presented weekly progress to the team.")
    m = analyzer.assess_requirement(Requirement(skill="Communication"), retriever)
    assert m.status == "matched" and m.evidence_type == "inferred" and m.page == chunk.page


def test_importance_is_carried_over(retriever, monkeypatch):
    fake_judge(monkeypatch, status="weak", evidence="Python, SQL, Power BI, Excel, Pandas")
    m = analyzer.assess_requirement(Requirement(skill="Python", importance="nice"), retriever)
    assert m.importance == "nice"


def test_analyze_returns_one_match_per_requirement(retriever, monkeypatch):
    def fake(system, user, schema, retries=2):
        if schema is RequirementList:
            return RequirementList(requirements=[Requirement(skill="SQL"),
                                                 Requirement(skill="Docker", importance="nice")])
        return MatchLLM(requirement="x", status="matched",
                        evidence="Wrote SQL queries (joins, window functions) on an employee database")

    monkeypatch.setattr(analyzer.llm, "complete_structured", fake)
    matches = analyzer.analyze("Need SQL. Docker is a plus.", retriever)
    assert [m.requirement for m in matches] == ["SQL", "Docker"]
    assert matches[1].status == "missing" and matches[1].importance == "nice"


def test_empty_job_description_gives_friendly_error():
    with pytest.raises(CareerLensError):
        analyzer.extract_requirements("   ")


def test_learning_plan_uses_curated_links_only(monkeypatch):
    def fake(system, user, schema, retries=2):
        assert schema is LearningPlanLLM
        return LearningPlanLLM(steps=[
            LearningStepLLM(skill="SQL", what_to_learn="joins", mini_project="query a sales dataset"),
            LearningStepLLM(skill="Underwater Basket Weaving", what_to_learn="x", mini_project="y"),
        ])

    monkeypatch.setattr(analyzer.llm, "complete_structured", fake)
    from src.schemas import Match
    plan = analyzer.learning_plan([Match(requirement="SQL", status="missing"),
                                   Match(requirement="Underwater Basket Weaving", status="missing")])
    assert any(r.url == "https://sqlbolt.com" for r in plan.steps[0].resources)
    assert plan.steps[1].resources[0].url is None  # unknown skill -> a search hint, never an invented link


def test_check_rewrite_flags_invented_and_dropped_facts():
    original = "Built a Power BI dashboard for 3 departments"
    assert analyzer.check_rewrite(original, "Built a Power BI dashboard covering 3 departments") == []
    assert any("New numbers" in i for i in analyzer.check_rewrite(original, "Built a Power BI dashboard for 3 departments, cutting costs 40%"))
    assert any("dropped" in i for i in analyzer.check_rewrite(original, "Built a Power BI dashboard"))
    assert any("Power BI" in i for i in analyzer.check_rewrite(original, "Built a dashboard for 3 departments"))


def test_rewrite_retries_once_and_reports_remaining_issues(retriever, monkeypatch):
    answers = iter(["Built a dashboard for 3 departments, saving 40%",
                    "Built a Power BI dashboard for 3 departments [add metric]"])
    monkeypatch.setattr(analyzer.llm, "complete", lambda *a, **k: next(answers))
    result = analyzer.rewrite_bullet_checked("Built a Power BI dashboard for 3 departments", retriever)
    assert result.ok and "[add metric]" in result.text
