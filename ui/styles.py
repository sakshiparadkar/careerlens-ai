"""Dark graphite + teal theme. Only styling lives here, no logic."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #0F1419;  --surface: #171D24;  --surface-2: #1E2630;  --border: #2B3542;
    --text: #E6E9EF;  --muted: #9AA7B5;
    --teal: #2A9D8F;  --teal-btn: #1F8A7E;  --teal-btn-hover: #187568;
    --teal-soft: rgba(42,157,143,.16);
    --ok: #34A373;  --warn: #D4A23A;  --bad: #D2556A;
}

/* base size: change this one number to scale the whole app (16 = default) */
html { font-size: 19px; }

/* font */
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, button,
[data-testid="stCaptionContainer"], [data-baseweb="tab"] p {
    font-family: 'Inter', -apple-system, 'Segoe UI', Roboto, sans-serif !important;
}

/* Streamlit text sizes (forced so they actually grow) */
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { font-size: 1.05rem !important; line-height: 1.65; }
[data-testid="stWidgetLabel"] p { font-size: 1rem !important; font-weight: 500; }
textarea, input { font-size: 1.05rem !important; }
[data-testid="stCaptionContainer"] p { font-size: .92rem !important; }
[data-testid="stAlert"] p { font-size: 1rem !important; }
[data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span { font-size: .9rem !important; }
[data-testid="stExpander"] summary p { font-size: 1.05rem !important; font-weight: 600; }
[data-testid="stDataFrame"] { font-size: 1rem; }

[data-testid="stAppViewContainer"], .stApp { background: var(--bg); }
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1150px !important; padding-top: 1.6rem; }

/* hero */
.hero { background: var(--surface); border: 1px solid var(--border); border-left: 6px solid var(--teal);
    border-radius: 14px; padding: 1.7rem 2rem; margin-bottom: 1.3rem; }
.hero h1 { color: var(--text) !important; font-size: 2.3rem; margin: 0 0 .35rem 0; padding: 0; }
.hero p { color: var(--muted); font-size: 1.05rem; margin: 0 0 .9rem 0; }
.chips span, .chip { display: inline-block; background: var(--teal-soft); color: #7FD3C8;
    border: 1px solid rgba(42,157,143,.35); border-radius: 999px; padding: .2rem .85rem;
    margin: .15rem .4rem .15rem 0; font-size: .92rem; font-weight: 600; }
.chip.miss { background: rgba(210,85,106,.14); color: #F0A0AE; border-color: rgba(210,85,106,.4); }
.chip.have { background: rgba(52,163,115,.14); color: #8EDDB9; border-color: rgba(52,163,115,.4); }

/* steps */
.step { font-size: 1.3rem; font-weight: 700; margin: 1.1rem 0 .5rem 0; color: var(--text); }
.step b { background: var(--teal-btn); color: #fff; border-radius: 8px; padding: .1rem .6rem; margin-right: .6rem; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; flex-wrap: wrap; border-bottom: none; }
.stTabs [data-baseweb="tab"] { height: 3rem; padding: 0 1.1rem; border-radius: 10px;
    background: var(--surface); border: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] p { font-size: 1.05rem !important; font-weight: 600; color: var(--muted) !important; }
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
    border-radius: 10px; padding: .55rem 1.4rem; font-weight: 700; }
.stButton button p, .stDownloadButton button p,
[data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-primary"] p {
    color: #ffffff !important; font-weight: 700; font-size: 1rem !important; }
.stButton button:hover, .stDownloadButton button:hover,
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background: var(--teal-btn-hover) !important; }

/* metric cards */
.metric { background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: .9rem 1.1rem; height: 100%; }
.metric .m-label { color: var(--muted); font-size: .85rem; font-weight: 600; text-transform: uppercase; letter-spacing: .06em; }
.metric .m-value { color: var(--text); font-size: 2.1rem; font-weight: 800; line-height: 1.15; }
.metric .m-sub { color: var(--muted); font-size: .88rem; }
.metric.strong .m-value, .metric.ok .m-value { color: var(--ok); }
.metric.moderate .m-value, .metric.warn .m-value { color: var(--warn); }
.metric.weak .m-value, .metric.bad .m-value { color: var(--bad); }
.metric.teal .m-value { color: var(--teal); }

/* readiness banner */
.banner { border-radius: 12px; padding: 1rem 1.3rem; margin: .4rem 0 1rem 0;
    background: var(--surface); border: 1px solid var(--border); border-left: 6px solid var(--muted); }
.banner.strong { border-left-color: var(--ok); }
.banner.moderate { border-left-color: var(--warn); }
.banner.weak { border-left-color: var(--bad); }
.banner .b-title { font-size: 1.25rem; font-weight: 800; color: var(--text); }
.banner .b-text { color: var(--muted); margin-top: .2rem; }

/* skill cards */
.skill { background: var(--surface); border: 1px solid var(--border); border-left: 6px solid #666;
    border-radius: 12px; padding: .85rem 1.15rem; margin: .55rem 0; }
.skill.matched { border-left-color: var(--ok); }
.skill.weak { border-left-color: var(--warn); }
.skill.missing { border-left-color: var(--bad); }
.skill-head { display: flex; flex-wrap: wrap; align-items: center; gap: .45rem; }
.skill-name { font-size: 1.1rem; font-weight: 700; color: var(--text); margin-right: .3rem; }
.badge { font-size: .75rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em;
    border-radius: 6px; padding: .12rem .5rem; background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }
.badge.must { color: #7FD3C8; border-color: rgba(42,157,143,.5); }
.badge.explicit { color: #8EDDB9; border-color: rgba(52,163,115,.5); }
.badge.inferred { color: #E8C877; border-color: rgba(212,162,58,.5); }
.skill .ev { margin-top: .45rem; font-style: italic; color: #C9D2DE; }
.skill .pg { font-style: normal; color: var(--muted); font-size: .9rem; margin-left: .3rem; }
.skill .note, .skill .why { color: var(--muted); font-size: .95rem; margin-top: .3rem; }

/* misc */
.stMarkdown a { color: #7FD3C8; }
.rank { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: .9rem 1.2rem; margin: .5rem 0; }
</style>
"""