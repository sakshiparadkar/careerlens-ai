# 🔎 CareerLens: AI Resume-JD Skill Gap Analyzer

> Upload your resume and job descriptions. CareerLens tells you where you fit, where you don't, and what to learn next, **with proof quoted from your own resume**.

**Live demo:** _add your Streamlit Cloud / Hugging Face Spaces link here_

![demo](docs/demo.gif) <!-- add a screen recording GIF -->

## Why this project?
Students apply to many jobs without knowing why they get rejected. Most resume tools show a vague "72% match". CareerLens shows **which requirement is matched, weak or missing, and the exact resume line that proves it**. If the resume has no evidence, it says *"Not found in resume"* instead of guessing.

## Features
| Feature | How it works |
|---|---|
| Evidence-based skill match | JD requirements -> hybrid retrieval over resume chunks -> LLM judges matched / weak / missing |
| Groundedness check | The quoted evidence is verified to exist in the retrieved chunks, otherwise the result is downgraded |
| "Not found" honesty | Low-relevance retrieval returns nothing, and no LLM call is made |
| Learning plan | For each gap: what to learn + a mini-project idea |
| Chat with resume | RAG Q&A with page citations |
| Bullet rewriter | Rewrites using only facts already in the resume (`[add metric]` placeholders, never invented numbers) |
| Interview questions | Generated from the JD + your own projects |
| Multi-JD trends | % of JDs asking for each skill, compared with your resume |
| Usage log | SQLite log, export to CSV, build a Power BI dashboard on top |

## Architecture
```
PDF/TXT -> PyMuPDF (page-aware) -> LangChain splitter -> chunks (+page no.)
        -> Sentence-Transformers embeddings -> FAISS  \
        -> BM25 keyword index                          >-> RRF fusion -> (optional cross-encoder rerank)
JD -> LLM (Pydantic-validated JSON) -> requirements ---/        |
                                                               v
                          top-k chunks -> LLM judge -> verify quote -> Match(status, evidence, page)
```

## Tech stack
Python · Streamlit · LangChain (text splitters) · PyMuPDF · Sentence-Transformers · FAISS · BM25 (rank-bm25) · Cross-encoder reranker · Pydantic · Groq / Gemini (OpenAI-compatible API) · SQLite · Pandas · Power BI · Pytest · Docker · GitHub Actions

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # add your free GROQ_API_KEY or GEMINI_API_KEY
streamlit run app.py
```
Docker: `docker build -t careerlens . && docker run -p 8501:8501 --env-file .env careerlens`

## Evaluation
Retrieval is evaluated on a labelled set (`eval/gold.json`): 12 skills that ARE in the sample resume and 8 that are NOT.
- **hit@3**: for present skills, did the top-3 chunks contain the evidence?
- **notfound_acc**: for absent skills, did we correctly return nothing?

```bash
python -m src.evaluate
```

**Results** (paste the output of the command above here; do not type numbers by hand):

| chunk_size | mode | hit@3 | notfound_acc |
|---:|---|---:|---:|
| _run `python -m src.evaluate`_ | | | |

Then write 2 lines on what you learned (e.g. which chunk size and mode worked best, and why).

## Limitations & next steps
- Text-based PDFs only (OCR for scanned resumes is a future step)
- Skill vocabulary for multi-JD trends is a hand-written list (`src/skills.py`)
- The gold set is small and uses one sample resume; extend it with more resumes
- LLM judgments can still be wrong, so the evidence quote is shown for you to verify

## Privacy
Resumes are processed in-session. The demo uses a **fictional** sample resume. Don't upload other people's CVs to a public deployment.

## Project structure
```
app.py            Streamlit UI
src/loader.py     PDF/text -> pages
src/chunker.py    pages -> chunks (with page numbers)
src/retriever.py  FAISS + BM25 + RRF + reranker
src/analyzer.py   match, plan, chat, rewrite, interview
src/skills.py     multi-JD skill frequency
src/llm.py        Groq/Gemini wrapper + Pydantic validation
src/logger.py     SQLite usage log
src/evaluate.py   retrieval evaluation / ablations
tests/            pytest
```
