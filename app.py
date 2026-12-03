"""CareerLens UI (Streamlit). Run:  python -m streamlit run app.py
All logic lives in src/*, all styling in ui/*. This file only builds the screen."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src import analyzer, ats, compare, logger, report, scoring
from src.chunker import chunk_pages
from src.errors import CareerLensError
from src.loader import load_any, load_text
from src.retriever import HybridRetriever
from src.skills import extract_skills, skill_frequency, split_jds
from ui import charts
from ui import components as C
from ui.styles import CSS

st.set_page_config(page_title="CareerLens", page_icon="🔎", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)

# Fixed defaults (best configuration from the evaluation).
MODE, CHUNK_SIZE, OVERLAP, USE_RERANKER = "hybrid", 600, 80, False
SAMPLE = Path("eval/sample_resume.txt")
RESULTS = Path("eval/results.json")


def run_safely(fn, *args, spinner="Working...", **kwargs):
    """Run a backend function and show a calm, readable message if it fails."""
    try:
        with st.spinner(spinner):
            return fn(*args, **kwargs)
    except CareerLensError as err:
        st.error(f"⚠️ {err}")
    except Exception as err:  # unexpected: keep the technical details collapsed
        st.error("Something unexpected went wrong. Please try again.")
        with st.expander("Technical details"):
            st.code(f"{type(err).__name__}: {err}")
    return None


# =============== header + step 1: resume ===============
st.markdown(C.hero(), unsafe_allow_html=True)
if st.session_state.pop("deleted_notice", False):
    st.success("✅ Your data was deleted from this session and from the usage log.")
reset_n = st.session_state.get("reset_n", 0)  # changes after "Delete my data" so the widgets start fresh
st.markdown(C.step(1, "Upload your resume"), unsafe_allow_html=True)
with st.container(border=True):
    left, right = st.columns([3, 1])
    with left:
        uploaded = st.file_uploader("Resume (PDF or TXT)", type=["pdf", "txt"], key=f"resume_file_{reset_n}")
    with right:
        st.write("")
        use_sample = st.checkbox("Try the sample resume", key=f"use_sample_{reset_n}")
    st.caption("🔒 Your resume stays in this session. Don't upload other people's CVs to a public demo.")

with st.expander("🔒 Privacy and your data"):
    st.markdown(
        "- Your resume is read **in memory only**. It is never saved to disk or to a database.\n"
        "- The background usage log keeps only the feature name, a skill label, a score and a timing. "
        "It never contains resume text or your questions.\n"
        "- Short resume excerpts are sent to the AI provider (Groq or Gemini) to produce answers.\n"
        "- API keys are read from your `.env` file or Streamlit secrets, never from the code."
    )
    if st.button("🗑️ Delete my data", key="delete_data"):
        next_reset = reset_n + 1
        logger.clear_log()
        st.cache_data.clear()
        st.cache_resource.clear()
        st.session_state.clear()
        st.session_state["reset_n"] = next_reset
        st.session_state["deleted_notice"] = True
        st.rerun()

pages = []
if uploaded is not None:
    try:
        pages = load_any(uploaded.name, uploaded.getvalue())
    except CareerLensError as err:
        st.error(f"⚠️ {err}")
        st.stop()
elif use_sample and SAMPLE.exists():
    pages = load_text(SAMPLE.read_text(encoding="utf-8"))

if not pages:
    st.info("👆 Upload a text-based PDF resume, or tick **Try the sample resume** to start.")
    st.stop()

resume_text = "\n".join(p.text for p in pages)
fingerprint = hashlib.md5(resume_text.encode()).hexdigest()


@st.cache_resource(show_spinner="Reading your resume and building the search index (the first run downloads a small model)...")
def build_retriever(fp: str, size: int, overlap: int, rerank: bool, _pages):
    chunks = chunk_pages(_pages, size, overlap)
    try:
        return HybridRetriever(chunks, reranker_name="cross-encoder/ms-marco-MiniLM-L-6-v2" if rerank else None)
    except Exception:  # model could not be loaded (offline?) -> keyword search still works
        return HybridRetriever(chunks, embedder_name=None)


retriever = build_retriever(fingerprint, CHUNK_SIZE, OVERLAP, USE_RERANKER, pages)
if not retriever.dense_available:
    st.warning("Meaning-based search is unavailable (the model could not be loaded), so keyword search is "
               "being used. Results still work, but similar-meaning matches may be missed.")

detected = extract_skills(resume_text)
c1, c2, c3 = st.columns(3)
c1.markdown(C.metric("Pages read", len(pages), "from your resume"), unsafe_allow_html=True)
c2.markdown(C.metric("Searchable sections", len(retriever.chunks), "used as evidence"), unsafe_allow_html=True)
c3.markdown(C.metric("Skills detected", len(detected), "written by name"), unsafe_allow_html=True)
if detected:
    st.markdown(C.chips(detected, "have"), unsafe_allow_html=True)

st.markdown(C.step(2, "Choose what you want to do"), unsafe_allow_html=True)
tab_fit, tab_compare, tab_write, tab_insights = st.tabs(
    ["🎯 Job Fit", "⚖️ Compare Jobs", "✍️ Rewrite & Interview", "📈 Insights"]
)


@st.cache_data(show_spinner=False, max_entries=20)
def analyze_cached(jd: str, fp: str, _retriever):
    return analyzer.analyze(jd, _retriever, mode=MODE)


# =============== tab 1: job fit ===============
def render_fit(a: dict) -> None:
    matches = a["matches"]
    bd = scoring.breakdown(matches)
    rd = scoring.readiness(matches, bd)

    st.markdown(C.banner(rd.level, rd.headline, rd.recommendation), unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(C.metric("Fit score", f"{bd.percent}%", "weighted, see how below", rd.level), unsafe_allow_html=True)
    m2.markdown(C.metric("Must-have coverage", f"{bd.must_coverage}%", "mandatory skills", "teal"), unsafe_allow_html=True)
    m3.markdown(C.metric("Matched", bd.counts["matched"], "with proof", "ok"), unsafe_allow_html=True)
    m4.markdown(C.metric("Gaps", bd.counts["weak"] + bd.counts["missing"], "weak or missing", "bad"), unsafe_allow_html=True)

    st.write("")
    chart_col, text_col = st.columns([1, 1])
    with chart_col:
        st.markdown("#### Skill breakdown")
        st.plotly_chart(charts.status_donut(bd.counts), key="donut")
    with text_col:
        st.markdown("#### Strengths")
        for s in rd.strengths or ["No clearly matched must-have skills yet."]:
            st.markdown(f"- {s}")
        st.markdown("#### Gaps to close")
        for w in rd.weaknesses or ["No gaps found."]:
            st.markdown(f"- {w}")

    with st.expander("🧮 How is the score calculated?"):
        st.write(bd.explanation)
        st.dataframe(pd.DataFrame(bd.rows), hide_index=True)
        st.caption("Readiness rule: " + rd.rule)

    st.markdown("### Skills and evidence")
    groups = {s: [m for m in matches if m.status == s] for s in ("matched", "weak", "missing")}
    t_ok, t_weak, t_miss = st.tabs([f"✅ Matched ({len(groups['matched'])})",
                                    f"🟡 Weak ({len(groups['weak'])})",
                                    f"❌ Missing ({len(groups['missing'])})"])
    for tab, status, empty in ((t_ok, "matched", "Nothing here yet."),
                               (t_weak, "weak", "No weak matches."),
                               (t_miss, "missing", "Nothing missing, great!")):
        with tab:
            if not groups[status]:
                st.caption(empty)
            for m in groups[status]:
                st.markdown(C.skill_card(m), unsafe_allow_html=True)

    st.markdown("### 🧠 Learning plan")
    if st.button("Build my learning plan", key="plan_btn"):
        plan = run_safely(analyzer.learning_plan, matches, spinner="Building your plan...")
        if plan is not None:
            st.session_state["plan"] = plan
    plan = st.session_state.get("plan")
    if plan is None:
        st.caption("Click the button to get what to learn, a mini-project and free resources for each gap.")
    elif not plan.steps:
        st.success("No gaps found. You're a strong fit for this role!")
    for s in (plan.steps if plan else []):
        with st.container(border=True):
            st.markdown(f"**📚 {s.skill}**")
            st.markdown(f"**Learn:** {s.what_to_learn}")
            st.markdown(f"**Mini-project:** {s.mini_project}")
            links = " · ".join(f"[{r.name}]({r.url})" if r.url else r.name for r in s.resources)
            st.markdown(f"**Start here:** {links}")

    ats_res = None
    try:
        ats_res = ats.check(a["jd"], resume_text)
    except CareerLensError:
        pass
    if ats_res is not None:
        with st.expander(f"🤖 ATS keyword check ({ats_res.coverage_percent}% of skill keywords found)"):
            st.markdown("**Found in your resume**")
            st.markdown(C.chips([k.keyword for k in ats_res.found], "have") or "_none_", unsafe_allow_html=True)
            st.markdown("**Missing from your resume**")
            st.markdown(C.chips([k.keyword for k in ats_res.missing], "miss") or "_none_", unsafe_allow_html=True)
            for tip in ats_res.suggestions:
                st.markdown(f"- {tip}")
            st.caption("Tips: " + " ".join(ats.GENERAL_TIPS))

    try:
        pdf = report.build_pdf(a["title"], matches, bd, rd, st.session_state.get("plan"), ats_res)
        st.download_button("📄 Download full report (PDF)", pdf, "careerlens_report.pdf", "application/pdf")
    except Exception:
        st.warning("The PDF report could not be created right now.")


with tab_fit:
    with st.container(border=True):
        st.markdown("#### 📋 Paste a job description")
        jd = st.text_area("Job description", height=230, key="jd_main", label_visibility="collapsed",
                          placeholder="Paste the full job description here...")
        go = st.button("🚀 Analyze my fit", key="analyze_btn")
    if go:
        if not jd.strip():
            st.warning("Please paste a job description first.")
        else:
            matches = run_safely(analyze_cached, jd, fingerprint, retriever,
                                 spinner="Reading the job description and checking your resume (10 to 20 seconds)...")
            if matches is not None:
                first_line = jd.strip().splitlines()[0].strip()
                st.session_state["analysis"] = {"jd": jd, "matches": matches,
                                                "title": first_line if len(first_line) <= 70 else "Pasted job description"}
                st.session_state.pop("plan", None)
                st.session_state["jd_iq"] = jd  # pre-fill the interview tab (that box is created later in the script)
    analysis = st.session_state.get("analysis")
    if analysis:
        render_fit(analysis)
    else:
        st.info("Paste a job description above and press **Analyze my fit**. You'll get a readiness verdict, "
                "evidence from your resume, a learning plan and a PDF report.")

# =============== tab 2: compare jobs ===============
with tab_compare:
    with st.container(border=True):
        st.markdown("#### ⚖️ Which job fits your resume best?")
        st.caption("Paste several job descriptions. Start each with its title and separate them with a line "
                   "containing only `---`. This is a quick keyword-based comparison (instant and free).")
        raw = st.text_area("Job descriptions", height=260, key="compare_raw", label_visibility="collapsed",
                           placeholder="Data Analyst\nNeed SQL, Python and Power BI...\n---\nBusiness Analyst\nNeed Excel, Jira and stakeholder management...")
        go_cmp = st.button("⚖️ Compare jobs", key="compare_btn")
    if go_cmp:
        if not raw.strip():
            st.warning("Please paste at least one job description.")
        else:
            results = run_safely(compare.compare_jobs, raw, retriever.chunks, spinner="Comparing jobs...")
            if results is not None:
                st.session_state["compare"] = results
    results = st.session_state.get("compare")
    if results:
        best = results[0]
        if best.total:
            st.markdown(C.banner("strong" if best.percent >= 75 else "moderate" if best.percent >= 50 else "weak",
                                 f"Best match: {best.title}",
                                 f"{best.percent}% compatible, {best.matched} of {best.total} skills found."),
                        unsafe_allow_html=True)
        scored = [r for r in results if r.total]
        if scored:
            st.plotly_chart(charts.ranking_bar([r.title for r in scored], [r.percent for r in scored]), key="rank")
        table = pd.DataFrame([{
            "Rank": i, "Job": r.title, "Fit %": r.percent, "Must-have coverage %": r.must_coverage,
            "Skills found": f"{r.matched}/{r.total}", "Missing must-haves": ", ".join(r.missing_must) or "none",
        } for i, r in enumerate(results, start=1)])
        st.dataframe(table, hide_index=True)
        for r in results:
            with st.expander(f"{r.title}: details"):
                if r.note:
                    st.caption(r.note)
                for m in r.matches:
                    st.markdown(C.skill_card(m), unsafe_allow_html=True)
    else:
        st.info("Paste 2 or more job descriptions to see them ranked by how well your resume matches.")

# =============== tab 3: rewrite + interview ===============
with tab_write:
    with st.container(border=True):
        st.markdown("#### ✍️ Bullet rewriter")
        st.caption("Keeps every fact from your original line and uses only facts from your resume. "
                   "Missing numbers become [add metric].")
        bullet = st.text_input("Resume bullet", key="bullet", label_visibility="collapsed",
                               placeholder="e.g. Worked on Power BI dashboard")
        if st.button("✨ Rewrite it", key="rewrite_btn"):
            result = run_safely(analyzer.rewrite_bullet_checked, bullet, retriever, MODE, spinner="Rewriting...")
            if result is not None:
                st.markdown("**Original:** " + bullet)
                if result.ok:
                    st.success(result.text)
                else:
                    st.warning("Check this rewrite before using it:")
                    st.code(result.text, language=None)
                    for issue in result.issues:
                        st.markdown(f"- {issue}")
                if result.hits:
                    with st.expander("Resume text used as context"):
                        for h in result.hits:
                            st.markdown(f"**Page {h.chunk.page}**")
                            st.write(h.chunk.text)
    with st.container(border=True):
        st.markdown("#### 🎤 Interview questions from your own projects")
        jd_iq = st.text_area("Job description", height=170, key="jd_iq", label_visibility="collapsed",
                             placeholder="Paste the job description here (it is filled in automatically "
                                         "after you analyze a job in the Job Fit tab)...")
        if st.button("🎯 Generate questions", key="iq_btn"):
            text = run_safely(analyzer.interview_questions, jd_iq, retriever, spinner="Thinking like an interviewer...")
            if text:
                st.markdown(text)

# =============== tab 4: insights ===============
with tab_insights:
    with st.container(border=True):
        st.markdown("#### 📊 What do employers ask for the most?")
        st.caption("Paste several job descriptions separated by a line containing only `---`.")
        raw_multi = st.text_area("Job descriptions", height=220, key="multi", label_visibility="collapsed",
                                 placeholder="JD 1...\n---\nJD 2...\n---\nJD 3...")
        go_multi = st.button("🔥 Find in-demand skills", key="multi_btn")
    if go_multi:
        jds = split_jds(raw_multi)
        if not jds:
            st.warning("Please paste at least one job description.")
        else:
            freq = skill_frequency(jds)
            st.markdown(f"**Analyzed {len(jds)} job description(s).**")
            if freq.empty:
                st.warning("No known skills found. You can add more terms in src/skills.py.")
            else:
                mine = set(detected)
                freq["in_your_resume"] = freq["skill"].isin(mine)
                st.plotly_chart(charts.skill_demand_bar(freq["skill"], freq["percent"], freq["in_your_resume"]),
                                key="demand")
                st.caption("Teal = in your resume, red = not found in your resume.")
                st.dataframe(freq, hide_index=True)
                gaps = freq[~freq["in_your_resume"]].head(5)["skill"].tolist()
                if gaps:
                    st.warning("Most in-demand skills missing from your resume: " + ", ".join(gaps))
                else:
                    st.success("Your resume covers every skill found in these job descriptions.")

    st.markdown("### ✅ How accurate is CareerLens?")
    if RESULTS.exists():
        try:
            res = json.loads(RESULTS.read_text(encoding="utf-8"))
            df = pd.DataFrame(res["retrieval"])
            hit_col = f"hit@{res['k']}"
            top = df.sort_values([hit_col, "page_acc"], ascending=False).iloc[0]
            st.caption(f"Measured on {res['gold_size']} labelled questions ({res['resume']}), "
                       f"generated {res['generated_at']}. Meaning-based search: {'on' if res['dense'] else 'off'}.")
            a1, a2, a3, a4 = st.columns(4)
            a1.markdown(C.metric("Evidence found", f"{top[hit_col]:.0%}", f"best setting, top-{res['k']}", "teal"), unsafe_allow_html=True)
            a2.markdown(C.metric("Correct page cited", f"{top['page_acc']:.0%}", "best setting", "teal"), unsafe_allow_html=True)
            a3.markdown(C.metric("Missing skills caught", f"{top['missing_detect']:.0%}", "keyword check", "teal"), unsafe_allow_html=True)
            a4.markdown(C.metric("Not-found by search", f"{top['retrieval_notfound']:.0%}", "absent skills", "teal"), unsafe_allow_html=True)
            st.dataframe(df, hide_index=True)
            e2e = res.get("end_to_end")
            if e2e:
                st.markdown(f"**End-to-end with the AI judge:** status accuracy {e2e['status_accuracy']:.0%}, "
                            f"evidence quote valid {e2e['evidence_valid']:.0%}, "
                            f"citation page correct {e2e['citation_page_correct']:.0%}.")
        except Exception:
            st.warning("The evaluation results file could not be read. Run `python -m src.evaluate` again.")
    else:
        st.info("No evaluation results yet. Run `python -m src.evaluate` in your terminal to measure accuracy "
                "on the 30 labelled test questions. The numbers will appear here automatically.")
