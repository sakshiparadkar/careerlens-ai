# 🔎 CareerLens: AI Resume-to-Job Skill Gap Analyzer

> Upload your resume and a job description. CareerLens shows where you fit, where you don't, and what to learn next, **with proof quoted from your own resume**. If there is no evidence, it says so instead of guessing.

**Live demo:** _add your Streamlit Cloud / Hugging Face Spaces link here_

![demo](docs/demo.gif) <!-- add a short screen recording -->

## Why this project?
Students apply to many jobs without knowing why they get rejected. Most resume tools show a vague "72% match". CareerLens shows **which requirement is matched, weak or missing, the exact resume line that proves it, and exactly how the score was calculated.**

## Features
| Feature | How it works |
|---|---|
| **Evidence-based skill match** | Job requirements → hybrid retrieval over resume chunks → AI judges *matched / weak / missing* → code verifies the result |
| **Explicit vs inferred** | Each skill is labelled *Explicit* (written by name in the resume) or *Inferred* (only implied by a project description) |
| **Must-have vs nice-to-have** | Mandatory requirements count double in the score |
| **Explained score** | The app shows the exact formula and a per-skill points table |
| **Never invents facts** | Quotes are checked against the resume text; a skill that is literally written in the resume can never be called "missing"; unverifiable quotes are replaced by real resume text |
| **Job readiness report** | Strong / moderate / weak fit, strengths, gaps and an application recommendation (transparent rules, no AI guesswork) |
| **Compare jobs** | Paste several job descriptions and rank them by how well your resume matches |
| **ATS keyword checker** | Missing job keywords plus truthful suggestions (learn it first, don't fake it) |
| **Learning plan** | What to learn, a mini-project and curated free resources (links are fixed in code, never AI-generated) |
| **Bullet rewriter** | Keeps every original fact, number and tool; invented numbers are detected and flagged |
| **Interview questions** | Generated from the job description and your own projects |
| **PDF report** | Score, readiness, evidence, learning plan and ATS gaps in one download |
| **Privacy controls** | Resume is processed in memory only; one-click **Delete my data** |

## Architecture
```
PDF/TXT -> PyMuPDF (page-aware) -> LangChain splitter -> chunks (+ page number)
        -> Sentence-Transformers embeddings -> FAISS  \
        -> BM25 keyword index                          >-> RRF fusion -> (optional cross-encoder rerank)
JD -> LLM (Pydantic-validated JSON) -> requirements ---/        |
                                                               v
   keyword check ("is the skill literally written?") + top-k chunks -> LLM judge
        -> verify quote exists in resume -> Match(status, explicit/inferred, evidence, page)
        -> weighted score -> readiness report -> PDF / ATS / learning plan
```

## Tech stack
Python · Streamlit · LangChain (text splitters) · PyMuPDF · Sentence-Transformers · FAISS · BM25 (rank-bm25) · Cross-encoder reranker · Pydantic · Groq / Gemini (OpenAI-compatible API) · Plotly · ReportLab · SQLite · Pandas · Power BI · Pytest · Docker · GitHub Actions

## Run locally
```bash
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Mac/Linux: cp .env.example .env   (then add your key)
python -m streamlit run app.py
```
Docker: `docker build -t careerlens . && docker run -p 8501:8501 --env-file .env careerlens`

**Deploying (Streamlit Cloud):** put `GROQ_API_KEY` (and optionally `LLM_PROVIDER`, `LLM_MODEL`) in the app's **Secrets**. Never commit `.env`.

## Evaluation
30 hand-labelled questions in `eval/gold.json` run against a fictional 2-page resume (`eval/sample_resume.txt`): 16 skills written by name, 4 implied by projects, 10 absent from the resume. All numbers below come from running the code. Nothing is typed by hand.

| Metric | Meaning |
|---|---|
| `hit@3` | Skill is in the resume: do the top-3 retrieved chunks contain the evidence? |
| `page_acc` | Is the first matching chunk on a correct page (citation check)? |
| `retrieval_notfound` | Skill is absent: did retrieval correctly return nothing? |
| `explicit_detect` | Skill is written in the resume: does the keyword check find it? |
| `missing_detect` | Skill is absent: does the keyword check correctly find nothing? |

```bash
python -m src.evaluate --update-readme          # retrieval metrics (no API key needed)
python -m src.evaluate --llm --update-readme    # plus an end-to-end run through the AI judge
```

<!-- RESULTS_START -->
_Not generated yet. Run `python -m src.evaluate --update-readme` and this table fills in automatically._
<!-- RESULTS_END -->

After running it, add 2 lines here about what you learned (for example, which chunk size and search mode worked best, and why).

## Usage analytics (Power BI)
The app keeps a small SQLite log in the background (`data/usage.db`): feature name, skill label, score and timing. It never stores resume text or your questions.
```bash
python -m src.logger          # exports data/usage_log.csv
```
In Power BI: **Get data → Text/CSV → data/usage_log.csv**, then build visuals such as most-checked skills, not-found rate and latency over time.

## Tests
```bash
python -m pytest -q
```
Covers chunking and page numbers, explicit-skill detection, the AI-answer safety checks (fabricated quotes, "never missing" rule), scoring and readiness, ATS, job comparison, PDF generation, invalid-PDF handling, the delete-data log, and consistency of the 30 gold labels with the sample resume. The AI is replaced by a fake in tests, so they run offline.

## Limitations and next steps
- Text-based PDFs only (OCR for scanned resumes is a future step)
- The skill list for ATS, job comparison and trends is hand-written (`src/skills.py`); job comparison is keyword-based on purpose (fast and free)
- The gold set uses one fictional resume. Add more resumes and labels for stronger evidence
- AI judgements can still be wrong, so every verdict shows its evidence quote to verify
- Learning-resource links are curated by hand and should be re-checked now and then

## Privacy
Resumes are processed in memory and never saved. Short excerpts are sent to the AI provider to produce answers. The demo uses a **fictional** sample resume. Don't upload other people's CVs to a public deployment.

## Project structure
```
app.py             Streamlit screen (UI only)
ui/                styles, HTML components, Plotly charts
src/loader.py      PDF/text -> pages (friendly errors)
src/chunker.py     pages -> chunks with page numbers
src/retriever.py   FAISS + BM25 + RRF + optional reranker
src/analyzer.py    match, learning plan, rewrite, interview questions
src/scoring.py     weighted score + readiness rules
src/skills.py      skill list, explicit-skill detection, rule-based requirements
src/ats.py         ATS keyword checker
src/compare.py     rank several jobs
src/report.py      PDF report
src/llm.py         Groq/Gemini wrapper + Pydantic validation
src/logger.py      SQLite usage log + delete
src/evaluate.py    30-question evaluation
tests/             pytest
```
