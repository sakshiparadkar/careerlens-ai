"""Midnight Navy + Teal theme (dark). Only styling lives here, no logic."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #0B1220;  --surface: #121B2E;  --surface-2: #18233A;  --border: #223049;
    --text: #E6EBF5;  --muted: #93A1B8;
    --teal: #14A38B;  --teal-btn: #0F8F7A;  --teal-btn-hover: #0B7664;
    --teal-soft: rgba(20,163,139,.14);  --teal-text: #6FD6C4;
    --ok: #34A373;  --warn: #D4A23A;  --bad: #D2556A;
    --font: 'Inter', 'Segoe UI', system-ui, sans-serif;
}

/* font: applied to text elements only (not to icon spans) */
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
.stApp button, .stApp input, .stApp textarea, .stApp a, .stApp [data-testid="stMarkdownContainer"],
.hero, .hero *, .features *, .metric *, .banner *, .skill *, .step, .step *, .chip, .rank * {
    font-family: var(--font);
}
html { font-size: 17px; }
.stApp p, .stApp li { line-height: 1.6; }
h1, h2, h3, h4 { letter-spacing: -0.01em; font-weight: 700; }
[data-testid="stAppViewContainer"], .stApp { background: var(--bg); }
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1150px !important; padding-top: 1.6rem; }

/* hero */
.hero { background: var(--surface); border: 1px solid var(--border); border-left: 5px solid var(--teal);
    border-radius: 14px; padding: 1.6rem 2rem; margin-bottom: 1rem; }
.hero h1 { color: var(--text) !important; font-size: 2.2rem; font-weight: 800; margin: 0 0 .3rem 0; padding: 0; }
.hero p { color: var(--muted); font-size: 1.02rem; margin: 0; }

/* feature boxes (minimal highlight) */
.features { display: grid; grid-template-columns: repeat(4, 1fr); gap: .8rem; margin-bottom: 1.2rem; }
@media (max-width: 900px) { .features { grid-template-columns: repeat(2, 1fr); } }
.feature { background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--teal);
    border-radius: 12px; padding: .85rem 1rem; transition: transform .15s ease, border-color .15s ease; }
.feature:hover { transform: translateY(-2px); border-color: var(--teal); }
.feature .f-title { color: var(--text); font-weight: 700; font-size: .95rem; }
.feature .f-text { color: var(--muted); font-size: .82rem; margin-top: .2rem; line-height: 1.45; }

/* chips */
.chip { display: inline-block; background: var(--teal-soft); color: var(--teal-text);
    border: 1px solid rgba(20,163,139,.35); border-radius: 999px; padding: .18rem .8rem;
    margin: .15rem .4rem .15rem 0; font-size: .84rem; font-weight: 600; }
.chip.miss { background: rgba(210,85,106,.13); color: #F0A0AE; border-color: rgba(210,85,106,.4); }
.chip.have { background: rgba(52,163,115,.13); color: #8EDDB9; border-color: rgba(52,163,115,.4); }

/* steps */
.step { font-size: 1.25rem; font-weight: 700; margin: 1.1rem 0 .5rem 0; color: var(--text); }
.step b { background: var(--teal-btn); color: #fff; border-radius: 8px; padding: .1rem .6rem; margin-right: .6rem; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; flex-wrap: nowrap; border-bottom: none; }
.stTabs [data-baseweb="tab"] { height: 2.9rem; padding: 0 1.1rem; border-radius: 10px;
    background: var(--surface); border: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] p { font-size: .93rem; font-weight: 600; color: var(--muted) !important; }
.stTabs [aria-selected="true"] { background: var(--teal-btn); border-color: var(--teal-btn); }
.stTabs [aria-selected="true"] p { color: #ffffff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* inputs + buttons */
textarea, input { border-radius: 10px !important; }
[data-baseweb="textarea"]:focus-within, [data-baseweb="input"]:focus-within {
    border-color: var(--teal) !important; box-shadow: 0 0 0 1px var(--teal) !important; }
.stButton button, .stDownloadButton button,
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] {
    background: var(--teal-btn) !important; color: #ffffff !important; border: none !important;
    border-radius: 10px; padding: .55rem 1.4rem; font-weight: 600; }
.stButton button p, .stDownloadButton button p,
[data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-primary"] p {
    color: #ffffff !important; font-weight: 600; }
.stButton button:hover, .stDownloadButton button:hover,
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background: var(--teal-btn-hover) !important; }

/* metric cards */
.metric { background: var(--surface); border: 1px solid var(--border); border-top: 3px solid var(--border);
    border-radius: 12px; padding: .9rem 1.1rem; height: 100%; }
.metric .m-label { color: var(--muted); font-size: .76rem; font-weight: 600; text-transform: uppercase; letter-spacing: .07em; }
.metric .m-value { color: var(--text); font-size: 2rem; font-weight: 800; line-height: 1.2; }
.metric .m-sub { color: var(--muted); font-size: .8rem; }
.metric.teal { border-top-color: var(--teal); }
.metric.strong, .metric.ok { border-top-color: var(--ok); }
.metric.moderate, .metric.warn { border-top-color: var(--warn); }
.metric.weak, .metric.bad { border-top-color: var(--bad); }
.metric.strong .m-value, .metric.ok .m-value { color: var(--ok); }
.metric.moderate .m-value, .metric.warn .m-value { color: var(--warn); }
.metric.weak .m-value, .metric.bad .m-value { color: var(--bad); }
.metric.teal .m-value { color: var(--teal-text); }

/* readiness banner */
.banner { border-radius: 12px; padding: 1rem 1.3rem; margin: .4rem 0 1rem 0;
    background: var(--surface); border: 1px solid var(--border); border-left: 5px solid var(--muted); }
.banner.strong { border-left-color: var(--ok); }
.banner.moderate { border-left-color: var(--warn); }
.banner.weak { border-left-color: var(--bad); }
.banner .b-title { font-size: 1.2rem; font-weight: 800; color: var(--text); }
.banner .b-text { color: var(--muted); margin-top: .2rem; }

/* skill cards */
.skill { background: var(--surface); border: 1px solid var(--border); border-left: 5px solid #5a6578;
    border-radius: 12px; padding: .85rem 1.15rem; margin: .55rem 0; }
.skill.matched { border-left-color: var(--ok); }
.skill.weak { border-left-color: var(--warn); }
.skill.missing { border-left-color: var(--bad); }
.skill-head { display: flex; flex-wrap: wrap; align-items: center; gap: .45rem; }
.skill-name { font-size: 1.05rem; font-weight: 700; color: var(--text); margin-right: .3rem; }
.badge { font-size: .68rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em;
    border-radius: 6px; padding: .12rem .5rem; background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }
.badge.must { color: var(--teal-text); border-color: rgba(20,163,139,.5); }
.badge.explicit { color: #8EDDB9; border-color: rgba(52,163,115,.5); }
.badge.inferred { color: #E8C877; border-color: rgba(212,162,58,.5); }
.skill .ev { margin-top: .45rem; font-style: italic; color: #C9D3E4; }
.skill .pg { font-style: normal; color: var(--muted); font-size: .85rem; margin-left: .3rem; }
.skill .note, .skill .why { color: var(--muted); font-size: .87rem; margin-top: .3rem; }

/* misc */
.stMarkdown a { color: var(--teal-text); }
</style>
"""
