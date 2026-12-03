import re
from pathlib import Path

from src.analyzer import quote_in_hits
from src.chunker import Chunk, chunk_pages
from src.loader import Page, load_text
from src.retriever import Hit, rrf, tokenize
from src.skills import extract_skills, skill_frequency, split_jds


def test_chunks_keep_page_numbers():
    pages = [Page(1, "A " * 500), Page(2, "B " * 500)]
    chunks = chunk_pages(pages, chunk_size=200, overlap=20)
    assert {c.page for c in chunks} == {1, 2}
    assert all(len(c.text) <= 200 for c in chunks)


def test_load_text_empty():
    assert load_text("   ") == []


def test_load_text_page_break_makes_two_pages():
    pages = load_text("first page\n=== PAGE BREAK ===\nsecond page")
    assert [(p.number, p.text) for p in pages] == [(1, "first page"), (2, "second page")]


def test_rrf_prefers_items_ranked_high_in_both_lists():
    scores = rrf([[1, 2, 3], [1, 3, 2]])
    assert max(scores, key=scores.get) == 1


def test_tokenize_keeps_tech_terms():
    assert "c++" in tokenize("Knows C++ and C#") and "c#" in tokenize("Knows C++ and C#")


def test_extract_skills_word_boundaries():
    found = extract_skills("Strong SQL and Power BI; used git daily. No rust.")
    assert {"SQL", "Power BI", "Git"} <= set(found)
    assert "R" not in found


def test_skill_frequency_percentages():
    df = skill_frequency(["Need SQL and Python", "Need SQL", "Need Tableau"])
    sql = df[df.skill == "SQL"].iloc[0]
    assert sql.jd_count == 2 and sql.percent == 66.7


def test_split_jds():
    assert len(split_jds("job one\n---\njob two\n---\n\njob three")) == 3


def test_groundedness_check_accepts_real_quote_rejects_fake():
    hits = [Hit(Chunk(0, "Wrote SQL queries on the employee database.", 2), 1.0, 0.8, 1.0)]
    assert quote_in_hits("wrote   SQL queries", hits) == (True, 2)
    assert quote_in_hits("Led a team of 10 engineers", hits) == (False, None)
