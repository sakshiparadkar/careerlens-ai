"""CareerLens - Streamlit UI.  Run:  python -m streamlit run app.py"""
import hashlib
import html
from pathlib import Path

import streamlit as st

from src import analyzer
from src.chunker import chunk_pages
from src.loader import load_any, load_text
from src.retriever import HybridRetriever
from src.skills import extract_skills, skill_frequency, split_jds

st.set_page_config(page_title="CareerLens", page_icon="🔎", layout="wide")

# Fixed defaults (best config from evaluation). Change here if you want to experiment.
MODE, CHUNK_SIZE, OVERLAP, USE_RERANKER = "hybrid", 600, 80, False
SAMPLE_DIR = Path("eval")

# ---------------- styling ----------------
st.markdown(
    """
<style>
:root {
    --accent: #3b82f6;
    --accent-dark: #2563eb;
    --surface: #151b28;
    --surface-2: #1b2232;
    --border: #2a3347;
    --text: #e6e9ef;
    --muted: #9aa5b8;
    --ok: #34a373;
    --warn: #d4a23a;
    --bad: #d2556a;
}
html { font-size: 18px; }
.block-container { padding-top: 2rem; max-width: 1100px !important; }

/* hero banner: calm, one accent line */
.hero {
    background: var(--surface); border: 1px solid var(--border);
    border-left: 6px solid var(--accent); border-radius: 14px;
    padding: 1.8rem 2rem; margin-bottom: 1.6rem;
}
.hero h1 { color: var(--text); font-size: 2.5rem; margin: 0 0 .4rem 0; padding: 0; }
.hero p { color: var(--muted); font-size: 1.1rem; margin: 0 0 1rem 0; }
.chips span {
    display: inline-block; background: var(--surface-2); color: #c3cde0;
    border: 1px solid var(--border); border-radius: 999px;
    padding: .3rem .9rem; margin: 0 .5rem .5rem 0; font-weight: 600; font-size: .85rem;
}

/* step headings */
.step { font-size: 1.35rem; font-weight: 700; margin: 1.2rem 0 .5rem 0; color: var(--text); }
.step b { background: var(--accent); color: #fff; border-radius: 8px;
    padding: .1rem .6rem; margin-right: .6rem; }

/* tabs: compact, one row, readable */
.stTabs [data-baseweb="tab-list"] { gap: 8px; flex-wrap: nowrap; }
.stTabs [data-baseweb="tab"] {
    height: 3rem; padding: 0 1rem; border-radius: 10px;
    background: var(--surface); border: 1px solid var(--border);
}
.stTabs [data-baseweb="tab"] p { font-size: .95rem; font-weight: 600; color: var(--muted) !important; }
.stTabs [aria-selected="true"] { background: var(--accent); border-color: var(--accent); }
.stTabs [aria-selected="true"] p { color: #ffffff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* inputs and buttons */
textarea, input { border-radius: 10px !important; font-size: 1rem !important; }
.stButton button { border-radius: 10px; padding: .6rem 1.5rem; font-size: 1rem; font-weight: 600; }
.stButton button[kind="primary"] { background: var(--accent); border: none; color: #fff; }
.stButton button[kind="primary"]:hover { background: var(--accent-dark); color: #fff; }

/* result cards: muted status colours */
.card { border-radius: 12px; padding: .9rem 1.2rem; margin: .6rem 0;
    background: var(--surface); border: 1px solid var(--border); border-left: 6px solid #666; }
.card.matched { border-left-color: var(--ok); }
.card.weak    { border-left-color: var(--warn); }
.card.missing { border-left-color: var(--bad); }
.card h4 { margin: 0 0 .3rem 0; font-size: 1.1rem; color: var(--text); }
.card .tag { font-size: .72rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: .08em; margin-left: .6rem; color: var(--muted); }
.card.matched .tag { color: var(--ok); }
.card.weak .tag { color: var(--warn); }
.card.missing .tag { color: var(--bad); }
.card .ev { font-style: italic; color: #cfd6e4; }
.card .why { color: var(--muted); font-size: .9rem; }

/* score */
.score { text-align: center; border-radius: 14px; padding: 1.1rem;
    background: var(--surface); border: 1px solid var(--border); }
.score .num { font-size: 3.2rem; font-weight: 800; line-height: 1.1; color: var(--accent); }
.score .lbl { color: var(--muted); }

/* every button: solid blue so it is always visible */
.stButton button,
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {
    background: var(--accent) !important; color: #ffffff !important;
    border: none !important; box-shadow: 0 2px 8px rgba(59,130,246,.35);
}
.stButton button p, [data-testid="stBaseButton-secondary"] p,
[data-testid="stBaseButton-primary"] p { color: #ffffff !important; font-weight: 700; }
.stButton button:hover,
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-primary"]:hover { background: var(--accent-dark) !important; }

/* chat send arrow */
[data-testid="stChatInputSubmitButton"] {
    background: var(--accent) !important; color: #ffffff !important; opacity: 1 !important;
}
[data-testid="stChatInputSubmitButton"] svg { fill: #ffffff !important; color: #ffffff !important; }
[data-testid="stChatInput"] { border-color: var(--accent) !important; }

/* blue focus outline instead of Streamlit's default red */
[data-baseweb="textarea"]:focus-within,
[data-baseweb="input"]:focus-within,
[data-testid="stChatInput"]:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 1px var(--accent) !important;
}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------- hero ----------------
st.markdown(
    '<div class="hero">'
    "<h1>🔎 CareerLens</h1>"
    "<p>Stop guessing why you get rejected. See exactly which skills you have, "
    "which you don't, and what to learn next, with proof from your own resume.</p>"
    '<div class="chips">'
    "<span>✅ Evidence from your resume</span>"
    "<span>🎯 Skill gap in seconds</span>"
    "<span>🧠 Personal learning plan</span>"
    "<span>🎤 Interview prep</span>"
    "</div></div>",
    unsafe_allow_html=True,
)

# ---------------- step 1: resume ----------------
st.markdown('<div class="step"><b>1</b>Upload your resume</div>', unsafe_allow_html=True)
with st.container(border=True):
    col_a, col_b = st.columns([3, 1])
    with col_a:
        resume_file = st.file_uploader("Resume (PDF or TXT)", type=["pdf", "txt"])
    with col_b:
        st.write("")
        use_sample = st.checkbox("Try the sample resume")
    st.caption("🔒 Your resume stays in this session. Don't upload other people's CVs to a public demo.")

pages = []
if resume_file is not None:
    pages = load_any(resume_file.name, resume_file.getvalue())
elif use_sample and (SAMPLE_DIR / "sample_resume.txt").exists():
    pages = load_text((SAMPLE_DIR / "sample_resume.txt").read_text(encoding="utf-8"))

if not pages:
    st.info("👆 Upload a text-based PDF resume, or tick 'Try the sample resume' to start.")
    st.stop()


@st.cache_resource(show_spinner="Building index (embeddings + FAISS + BM25)...")
def build_retriever(fingerprint: str, size: int, ov: int, rerank: bool):
    chunks = chunk_pages(pages, size, ov)
    return HybridRetriever(
        chunks, reranker_name="cross-encoder/ms-marco-MiniLM-L-6-v2" if rerank else None
    )


fingerprint = hashlib.md5("".join(p.text for p in pages).encode()).hexdigest()
retriever = build_retriever(fingerprint, CHUNK_SIZE, OVERLAP, USE_RERANKER)
st.success(f"✅ Resume ready: {len(pages)} page(s), {len(retriever.chunks)} searchable chunks.")

st.markdown('<div class="step"><b>2</b>Pick what you want to do</div>', unsafe_allow_html=True)
tab_match, tab_chat, tab_write, tab_multi = st.tabs(
    ["🎯 Skill Gap", "💬 Chat", "✍️ Rewrite & Interview", "📊 In-Demand Skills"]
)


def show_error(err: Exception):
    st.error(f"{err}")


ICONS = {"matched": "✅", "weak": "🟡", "missing": "❌"}


def result_card(m) -> str:
    body = ""
    if m.evidence:
        body += f'<div class="ev">“{html.escape(m.evidence)}” <small>(page {m.page})</small></div>'
    if m.reason:
        body += f'<div class="why">{html.escape(m.reason)}</div>'
    return (
        f'<div class="card {m.status}"><h4>{ICONS[m.status]} {html.escape(m.requirement)}'
        f'<span class="tag">{m.status}</span></h4>{body}</div>'
    )


# ---------------- tab 1: skill gap ----------------
with tab_match:
    with st.container(border=True):
        st.markdown("#### 📋 Paste the job description")
        jd = st.text_area("Job description", height=240, key="jd_main", label_visibility="collapsed",
                          placeholder="Paste the full job description here...")
        go = st.button("🚀 Analyze my fit", type="primary")
    if go and jd.strip():
        try:
            with st.spinner("Reading the JD and checking your resume..."):
                matches = analyzer.analyze(jd, retriever, mode=MODE)
            st.session_state["matches"], st.session_state["jd"] = matches, jd
        except Exception as err:
            show_error(err)

    matches = st.session_state.get("matches")
    if matches:
        n = {s: sum(m.status == s for m in matches) for s in ICONS}
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown(
                f'<div class="score"><div class="num">{analyzer.score(matches)}%</div>'
                f'<div class="lbl">Fit score</div></div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(f"### ✅ {n['matched']} matched  ·  🟡 {n['weak']} weak  ·  ❌ {n['missing']} missing")
            st.caption("Score: matched = 1, weak = 0.5, missing = 0. Every ✅ and 🟡 shows proof from your resume.")
        for m in matches:
            st.markdown(result_card(m), unsafe_allow_html=True)
        if st.button("🧠 Create my learning plan"):
            try:
                with st.spinner("Building your plan..."):
                    plan = analyzer.learning_plan(matches)
                if not plan.steps:
                    st.balloons()
                    st.success("No gaps found. You're a strong fit!")
                for s in plan.steps:
                    with st.container(border=True):
                        st.markdown(f"**📚 {s.skill}**")
                        st.markdown(f"- **Learn:** {s.what_to_learn}\n- **Mini-project:** {s.mini_project}")
            except Exception as err:
                show_error(err)

# ---------------- tab 2: chat ----------------
with tab_chat:
    st.markdown("#### 💬 Ask anything about your resume")
    st.caption("Try: “Do I have any SQL project?”  or  “Do I know Tableau?”")
    q = st.chat_input("Ask about your resume...")
    if q:
        st.chat_message("user").write(q)
        try:
            answer, hits = analyzer.chat(q, retriever, mode=MODE)
            st.chat_message("assistant").write(answer)
            for h in hits:
                with st.expander(f"📄 Source: page {h.chunk.page} (similarity {h.dense:.2f})"):
                    st.write(h.chunk.text)
        except Exception as err:
            show_error(err)

# ---------------- tab 3: rewrite & interview ----------------
with tab_write:
    with st.container(border=True):
        st.markdown("#### ✍️ Bullet rewriter")
        st.caption("Uses only facts already in your resume. Missing numbers become [add metric].")
        bullet = st.text_input("Paste one resume bullet", label_visibility="collapsed",
                               placeholder="e.g. Worked on Power BI dashboard")
        if st.button("✨ Rewrite it") and bullet.strip():
            try:
                out, _ = analyzer.rewrite_bullet(bullet, retriever, mode=MODE)
                st.success(out)
            except Exception as err:
                show_error(err)
    with st.container(border=True):
        st.markdown("#### 🎤 Interview questions from your own projects")
        jd_iq = st.text_area("Job description", value=st.session_state.get("jd", ""), height=170,
                             key="jd_iq", label_visibility="collapsed",
                             placeholder="Paste the job description here...")
        if st.button("🎯 Generate questions") and jd_iq.strip():
            try:
                with st.spinner("Thinking like an interviewer..."):
                    st.markdown(analyzer.interview_questions(jd_iq, retriever))
            except Exception as err:
                show_error(err)

# ---------------- tab 4: multi-JD ----------------
with tab_multi:
    with st.container(border=True):
        st.markdown("#### 📊 What do employers ask for the most?")
        st.caption("Paste several job descriptions. Separate them with a line containing only `---`.")
        raw = st.text_area("Job descriptions", height=260, key="multi", label_visibility="collapsed",
                           placeholder="JD 1...\n---\nJD 2...\n---\nJD 3...")
        go_multi = st.button("🔥 Find in-demand skills", type="primary")
    if go_multi and raw.strip():
        jds = split_jds(raw)
        freq = skill_frequency(jds)
        st.markdown(f"### Analyzed **{len(jds)}** job descriptions")
        if freq.empty:
            st.warning("No known skills found. Add more terms in src/skills.py.")
        else:
            mine = set(extract_skills(" ".join(p.text for p in pages)))
            freq["in_your_resume"] = freq["skill"].isin(mine)
            st.bar_chart(freq.set_index("skill")["percent"])
            st.dataframe(freq, use_container_width=True)
            missing = freq[~freq["in_your_resume"]].head(5)["skill"].tolist()
            if missing:
                st.warning("🚨 Most in-demand skills missing from your resume: " + ", ".join(missing))
            else:
                st.success("🎉 Your resume covers every skill found in these job descriptions.")