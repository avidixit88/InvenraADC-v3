from __future__ import annotations

from pathlib import Path
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.clinicaltrials_client import ClinicalTrialsClient
from src.metrics import phase_distribution, status_distribution, target_metrics
from src.normalize import normalize_studies
from src.target_registry import load_targets, query_terms_for_target

APP_TITLE = "Invenra ADC Capital Map"
DATA_PATH = Path("data/adc_targets.csv")

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

:root {
  --iv-bg: #050710;
  --iv-panel: rgba(13, 18, 33, .82);
  --iv-panel-2: rgba(15, 21, 38, .72);
  --iv-line: rgba(151, 92, 255, .22);
  --iv-line-soft: rgba(255,255,255,.075);
  --iv-purple: #9d4dff;
  --iv-purple-2: #7a35f0;
  --iv-blue: #4f8cff;
  --iv-teal: #25d6b5;
  --iv-green: #53e36b;
  --iv-orange: #ff7a1a;
  --iv-text: #f8f7ff;
  --iv-muted: rgba(248,247,255,.68);
  --iv-dim: rgba(248,247,255,.48);
}

html, body, [data-testid="stAppViewContainer"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif;
  background:
    radial-gradient(circle at 78% -12%, rgba(157,77,255,.21), transparent 32%),
    radial-gradient(circle at 8% 12%, rgba(30,79,255,.11), transparent 35%),
    radial-gradient(circle at 70% 92%, rgba(37,214,181,.08), transparent 28%),
    linear-gradient(180deg, #050710 0%, #070b15 50%, #050710 100%);
  color: var(--iv-text);
}

.block-container {
  padding-top: 1.05rem;
  padding-bottom: 3.5rem;
  max-width: 1480px;
}

#MainMenu, header, footer { visibility: hidden; }
[data-testid="stToolbar"] { display: none; }

[data-testid="stSidebar"] {
  background:
    radial-gradient(circle at 16% 0%, rgba(157,77,255,.14), transparent 25%),
    linear-gradient(180deg, rgba(4,8,18,.98), rgba(6,10,20,.99));
  border-right: 1px solid rgba(151,92,255,.18);
  min-width: 295px !important;
}
[data-testid="stSidebar"] > div { padding-top: 1.35rem; }
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] label { color: var(--iv-text) !important; }
[data-testid="stSidebar"] .stCaption { color: var(--iv-muted) !important; }
[data-testid="stSidebar"] section { color: var(--iv-text); }

.sidebar-brand {
  display: flex; align-items: center; gap: 12px;
  margin: 0 0 28px 0;
}
.brand-mark {
  width: 34px; height: 34px; border-radius: 12px;
  display: grid; place-items: center;
  color: #fff; font-weight: 900;
  background: radial-gradient(circle at 30% 25%, #bd7cff, #7a35f0 58%, #27114d);
  box-shadow: 0 0 30px rgba(157,77,255,.35);
}
.brand-name { font-size: 1.65rem; font-weight: 800; letter-spacing: -.055em; }
.sidebar-nav-title {
  color: var(--iv-dim); font-size: .72rem; letter-spacing: .18em; text-transform: uppercase;
  margin: 22px 0 8px;
}
.nav-pill {
  border: 1px solid rgba(255,255,255,.07);
  background: linear-gradient(135deg, rgba(157,77,255,.30), rgba(70,40,126,.18));
  border-radius: 13px;
  padding: 10px 12px;
  font-size: .92rem;
  color: var(--iv-text);
  margin-bottom: 7px;
}
.control-panel {
  border: 1px solid rgba(255,255,255,.09);
  background: linear-gradient(180deg, rgba(17,23,40,.92), rgba(9,13,24,.92));
  border-radius: 18px;
  padding: 20px 16px 18px;
  box-shadow: 0 18px 60px rgba(0,0,0,.35);
  margin-top: 18px;
}
.status-box {
  border: 1px solid rgba(77, 227, 107, .18);
  background: radial-gradient(circle at 0% 0%, rgba(77,227,107,.14), transparent 34%), rgba(255,255,255,.035);
  border-radius: 16px; padding: 14px; margin-top: 14px;
}
.status-dot { display:inline-block; width:9px; height:9px; border-radius:20px; background: var(--iv-green); margin-right:8px; box-shadow:0 0 14px rgba(83,227,107,.65); }
.layer-badge {
  border: 1px solid rgba(157,77,255,.22);
  background: rgba(157,77,255,.08);
  border-radius: 18px;
  padding: 15px;
  margin-top: 24px;
}

.topbar {
  display:flex; justify-content:space-between; align-items:center;
  margin: 4px 0 14px;
}
.top-eyebrow { color: var(--iv-muted); text-transform:uppercase; letter-spacing:.22em; font-size:.76rem; }
.top-dot { display:inline-block; width:10px; height:10px; border-radius:999px; background: var(--iv-purple); box-shadow:0 0 22px rgba(157,77,255,.72); margin-right:10px; }
.top-actions { display:flex; gap:10px; align-items:center; color:var(--iv-muted); }
.action-chip { border:1px solid rgba(255,255,255,.08); border-radius:14px; padding:9px 11px; background:rgba(255,255,255,.035); }

.hero-shell {
  position: relative;
  overflow: hidden;
  border: 1px solid rgba(151, 92, 255, .22);
  border-radius: 22px;
  padding: 30px 34px 30px;
  background:
    radial-gradient(circle at 86% 42%, rgba(157,77,255,.28), transparent 24%),
    radial-gradient(circle at 72% 12%, rgba(43,105,255,.14), transparent 30%),
    linear-gradient(135deg, rgba(16, 23, 42, .92), rgba(8, 12, 24, .78));
  box-shadow: 0 24px 85px rgba(0,0,0,.42);
  min-height: 222px;
}
.hero-shell:before {
  content:""; position:absolute; right:38px; top:22px; width:310px; height:180px;
  background:
    radial-gradient(circle at 72% 54%, rgba(255,83,204,.45), transparent 18%),
    radial-gradient(circle at 48% 44%, rgba(157,77,255,.55), transparent 14%),
    radial-gradient(circle at 63% 39%, rgba(79,140,255,.36), transparent 22%);
  filter: blur(7px); opacity:.62;
  border-radius:999px;
}
.hero-shell:after {
  content:"ADC"; position:absolute; right:56px; top:50px;
  font-size:92px; line-height:1; letter-spacing:-.12em; font-weight:900;
  color:rgba(255,255,255,.045);
  transform: rotate(-4deg);
}
.hero-content { position:relative; z-index:2; max-width: 860px; }
.hero-title {
  font-size: clamp(2.45rem, 4.6vw, 4.7rem);
  line-height: .95;
  letter-spacing: -.075em;
  margin: 0;
  font-weight: 900;
}
.hero-subtitle {
  color: var(--iv-muted);
  font-size: 1.03rem;
  line-height: 1.55;
  max-width: 870px;
  margin-top: 18px;
  margin-bottom: 0;
}
.pill-row { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 26px; }
.pill {
  display:inline-flex; align-items:center; gap:10px;
  border: 1px solid rgba(151,92,255,.16);
  background: rgba(255,255,255,.045);
  color: rgba(248,247,255,.86);
  border-radius: 12px;
  padding: 11px 14px;
  font-size: .87rem;
  backdrop-filter: blur(18px);
}
.pill-icon { width:24px; height:24px; border-radius:9px; display:grid; place-items:center; background:rgba(157,77,255,.16); color:#be8cff; }

.grid-gap { margin-top: 16px; }
.section-card {
  border: 1px solid rgba(255,255,255,.085);
  border-radius: 22px;
  padding: 22px 24px;
  background: linear-gradient(180deg, rgba(15,22,39,.80), rgba(8,12,24,.70));
  box-shadow: 0 18px 65px rgba(0,0,0,.27);
  margin-top: 16px;
}
.section-title { font-size:1.22rem; font-weight:760; letter-spacing:-.035em; margin:0 0 8px; }
.small-note { color: var(--iv-muted); font-size: .9rem; line-height: 1.55; }
.subtle { color: var(--iv-muted); }

.metric-card {
  min-height: 126px;
  border: 1px solid rgba(255,255,255,.085);
  border-radius: 18px;
  padding: 20px 20px 18px;
  background:
    radial-gradient(circle at 16% 22%, var(--metric-glow, rgba(157,77,255,.22)), transparent 28%),
    linear-gradient(180deg, rgba(16,23,42,.82), rgba(9,13,24,.78));
  box-shadow: 0 18px 55px rgba(0,0,0,.28);
}
.metric-inner { display:flex; align-items:center; gap:17px; }
.metric-icon {
  flex:0 0 auto; width:58px; height:58px; border-radius:50%;
  display:grid; place-items:center; font-size:1.55rem;
  background: radial-gradient(circle at 30% 20%, var(--metric-color, #9d4dff), rgba(157,77,255,.16));
  box-shadow: inset 0 0 18px rgba(255,255,255,.05), 0 0 35px var(--metric-glow, rgba(157,77,255,.18));
}
.metric-card .value { color: var(--iv-text); font-size: 2.0rem; font-weight: 850; line-height:1; }
.metric-card .label { color: var(--iv-text); font-size: .98rem; font-weight:650; margin-top:5px; }
.metric-card .note { color: var(--iv-muted); font-size: .84rem; margin-top: 5px; }

.metric-card.purple { --metric-color:#9d4dff; --metric-glow:rgba(157,77,255,.25); }
.metric-card.blue { --metric-color:#2d74ff; --metric-glow:rgba(45,116,255,.22); }
.metric-card.teal { --metric-color:#20d4b6; --metric-glow:rgba(32,212,182,.20); }
.metric-card.orange { --metric-color:#ff7a1a; --metric-glow:rgba(255,122,26,.20); }
.metric-card.green { --metric-color:#53e36b; --metric-glow:rgba(83,227,107,.20); }

.quick-card {
  border:1px solid rgba(255,255,255,.075); border-radius:16px; padding:18px;
  background: linear-gradient(180deg, rgba(20,28,48,.72), rgba(11,16,30,.78));
  min-height:92px;
}
.quick-row { display:flex; align-items:center; gap:15px; }
.quick-icon { width:46px; height:46px; border-radius:50%; display:grid; place-items:center; background:rgba(157,77,255,.16); font-size:1.35rem; }
.quick-title { font-weight:700; color:var(--iv-text); }
.quick-note { color:var(--iv-muted); font-size:.84rem; margin-top:4px; line-height:1.35; }

[data-testid="stDataFrame"] { border: 1px solid rgba(255,255,255,.08); border-radius: 18px; overflow: hidden; background: rgba(255,255,255,.025); }
.stTabs [data-baseweb="tab-list"] { gap: 8px; }
.stTabs [data-baseweb="tab"] {
  border-radius: 999px; padding: 8px 16px; background: rgba(255,255,255,.035);
  border: 1px solid rgba(255,255,255,.075); color: var(--iv-muted);
}
.stTabs [aria-selected="true"] { background: rgba(157,77,255,.22) !important; color: var(--iv-text) !important; border-color: rgba(157,77,255,.35) !important; }

.stButton > button, .stDownloadButton > button {
  border-radius: 14px !important;
  border: 1px solid rgba(157,77,255,.38) !important;
  background: linear-gradient(135deg, #9d4dff, #6e32df) !important;
  color: #fff !important;
  font-weight: 760 !important;
  min-height: 48px;
  box-shadow: 0 14px 34px rgba(157,77,255,.22);
}
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-1px); border-color: rgba(198,150,255,.65) !important; }

[data-baseweb="radio"] div, [data-baseweb="checkbox"] div { color: var(--iv-text) !important; }
.stSlider [data-baseweb="slider"] div { color: #9d4dff !important; }
hr { border-color: rgba(255,255,255,.08); }
</style>
""",
    unsafe_allow_html=True,
)


def metric_card(label: str, value: str, note: str = "", icon: str = "◈", tone: str = "purple") -> None:
    st.markdown(
        f"""
<div class="metric-card {tone}">
  <div class="metric-inner">
    <div class="metric-icon">{icon}</div>
    <div>
      <div class="value">{value}</div>
      <div class="label">{label}</div>
      <div class="note">{note}</div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def quick_card(icon: str, title: str, note: str) -> None:
    st.markdown(
        f"""
<div class="quick-card">
  <div class="quick-row">
    <div class="quick-icon">{icon}</div>
    <div>
      <div class="quick-title">{title}</div>
      <div class="quick-note">{note}</div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def get_targets() -> pd.DataFrame:
    return load_targets(DATA_PATH)


@st.cache_data(ttl=60 * 60, show_spinner=False)
def fetch_target_trials(target_name: str, query_terms: tuple[str, ...], max_records_per_query: int) -> pd.DataFrame:
    client = ClinicalTrialsClient()
    frames = []
    for term in query_terms:
        query = f'("{term}") AND (ADC OR "antibody-drug conjugate" OR "antibody drug conjugate") AND cancer'
        try:
            studies = client.search(query=query, max_records=max_records_per_query)
            if studies:
                frames.append(normalize_studies(studies, target=target_name, query=query))
        except Exception as exc:
            st.warning(f"ClinicalTrials.gov query failed for {target_name} / {term}: {exc}")
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True).drop_duplicates(subset=["nct_id", "target"])


def build_download(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def format_countries(series: pd.Series) -> int:
    countries = set()
    for item in series.dropna():
        for country in str(item).split("; "):
            if country.strip():
                countries.add(country.strip())
    return len(countries)


def style_metrics_table(metrics_df: pd.DataFrame):
    display_cols = [
        "target", "heat_score", "total_trials", "active_trials", "recruiting_trials",
        "late_phase_trials", "cumulative_enrollment", "sponsor_count", "country_count", "latest_update"
    ]
    return metrics_df[[c for c in display_cols if c in metrics_df.columns]]


def clean_plotly(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=14, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f8f7ff", family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"),
        legend=dict(bgcolor="rgba(0,0,0,0)")
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.07)", zerolinecolor="rgba(255,255,255,.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.04)", zerolinecolor="rgba(255,255,255,.1)")
    return fig


# Sidebar navigation and controls
targets = get_targets()

st.sidebar.markdown(
    """
<div class="sidebar-brand">
  <div class="brand-mark">✣</div>
  <div class="brand-name">invenra</div>
</div>
<div class="nav-pill">⌂ &nbsp; Overview</div>
<div class="sidebar-nav-title">Discovery</div>
<div class="small-note">⌗ &nbsp; Target Registry</div>
<div class="small-note" style="margin-top:10px;">⌕ &nbsp; Scan & Search</div>
<div class="sidebar-nav-title">Analytics</div>
<div class="small-note">⌬ &nbsp; Heatmap</div>
<div class="small-note" style="margin-top:10px;">♚ &nbsp; Sponsors</div>
<div class="small-note" style="margin-top:10px;">◌ &nbsp; Phases</div>
<div class="small-note" style="margin-top:10px;">◎ &nbsp; Geography</div>
""",
    unsafe_allow_html=True,
)

st.sidebar.markdown("<div class='control-panel'>", unsafe_allow_html=True)
st.sidebar.markdown("### Layer 1 Controls")
st.sidebar.caption("Configure scan parameters and run ClinicalTrials.gov searches using the v2 API.")
mode = st.sidebar.radio("Scan mode", ["Focused target", "Target basket"], horizontal=False)
include_assets = st.sidebar.toggle("Include known asset aliases", value=True)
max_records = st.sidebar.slider("Max records per query", min_value=25, max_value=500, value=150, step=25)
selected_tier = st.sidebar.multiselect(
    "Target tier",
    sorted(targets["tier"].unique()),
    default=sorted(targets["tier"].unique()),
)
filtered_targets = targets[targets["tier"].isin(selected_tier)].copy()

if mode == "Focused target":
    selected_target = st.sidebar.selectbox("ADC target", filtered_targets["target"].tolist(), index=0)
    selected_rows = filtered_targets[filtered_targets["target"].eq(selected_target)]
else:
    default_targets = ["HER2", "TROP2", "B7-H3", "B7-H4", "HER3", "CDH6", "CLDN18.2", "c-Met"]
    selected_names = st.sidebar.multiselect(
        "ADC target basket",
        filtered_targets["target"].tolist(),
        default=[x for x in default_targets if x in filtered_targets["target"].tolist()],
    )
    selected_rows = filtered_targets[filtered_targets["target"].isin(selected_names)]
run_scan = st.sidebar.button("⌕  Run Layer 1 Scan", type="primary", use_container_width=True)
st.sidebar.markdown("</div>", unsafe_allow_html=True)

st.sidebar.markdown(
    """
<div class="status-box"><span class="status-dot"></span><b>System Status</b><br><span class="small-note">API: Operational<br>Last check: Just now</span></div>
<div class="layer-badge"><b style="color:#be8cff; letter-spacing:.08em; font-size:.8rem;">LAYER 1</b><br><br><span class="small-note">ClinicalTrials.gov v2 is the foundational intelligence layer for ADC target tracking.</span><br><br><span style="color:#be8cff; font-size:.74rem; letter-spacing:.16em;">BUILT BY BUILDWELL</span></div>
""",
    unsafe_allow_html=True,
)

# Top bar and hero
st.markdown(
    """
<div class="topbar">
  <div class="top-eyebrow"><span class="top-dot"></span>Built By BuildWell · Invenra Layer 1</div>
  <div class="top-actions"><span class="action-chip">⇩</span><span class="action-chip">☼</span><span class="action-chip">RW ▾</span></div>
</div>
<div class="hero-shell">
  <div class="hero-content">
    <h1 class="hero-title">ADC Capital Map</h1>
    <p class="hero-subtitle">A clinical-trial intelligence layer for seeing where ADC activity is concentrating across target biology, sponsors, phase progression, enrollment scale, trial status, and geography.</p>
    <div class="pill-row">
      <span class="pill"><span class="pill-icon">🏛</span>ClinicalTrials.gov backbone</span>
      <span class="pill"><span class="pill-icon">◎</span>Target & alias registry</span>
      <span class="pill"><span class="pill-icon">♨</span>Enrollment-weighted heat</span>
      <span class="pill"><span class="pill-icon">▤</span>Server and database ready</span>
    </div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

alias_count = int(filtered_targets["alias_list"].apply(len).sum()) if "alias_list" in filtered_targets.columns else 0
c1, c2, c3, c4 = st.columns(4)
with c1: metric_card("Targets", f"{len(filtered_targets):,}", "In registry", "◎", "purple")
with c2: metric_card("Tiers", f"{filtered_targets['tier'].nunique():,}", ", ".join(sorted(filtered_targets['tier'].unique())), "⚗", "blue")
with c3: metric_card("Aliases", f"{alias_count:,}", "Search expansion", "⌬", "teal")
with c4: metric_card("Scans today", "0", "Ready to run", "▥", "orange")

# Pre-scan registry and orientation
reg_left, reg_right = st.columns([1.25, .95], gap="medium")
with reg_left:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Target registry</div>", unsafe_allow_html=True)
    st.markdown("<div class='small-note'>The registry is the control layer. Each target carries aliases and gene symbols so the scanner can catch trials that use drug, target, or biology-specific naming.</div>", unsafe_allow_html=True)
    with st.expander("View target registry", expanded=False):
        st.dataframe(filtered_targets[["tier", "target", "gene", "aliases", "notes"]], use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)
with reg_right:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Layer 1 purpose</div>", unsafe_allow_html=True)
    st.markdown("<div class='small-note'>This first layer tracks clinical activity as a proxy for where money, sponsor conviction, and competitive attention are moving across ADC targets.</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

if run_scan:
    all_frames = []
    scan_box = st.empty()
    progress = st.progress(0)
    total = max(len(selected_rows), 1)
    for i, (_, row) in enumerate(selected_rows.iterrows(), start=1):
        terms = tuple(query_terms_for_target(row, include_assets=include_assets))
        scan_box.markdown(
            f"""
<div class="section-card">
  <div class="top-eyebrow"><span class="top-dot"></span>Scanning target {i} of {total}</div>
  <h3 style="margin:.2rem 0 0;">{row['target']}</h3>
  <p class="small-note">Searching {len(terms)} target, gene, and asset aliases against ADC and cancer trial language.</p>
</div>
""",
            unsafe_allow_html=True,
        )
        df = fetch_target_trials(row["target"], terms, max_records)
        if not df.empty:
            all_frames.append(df)
        progress.progress(i / total)
    scan_box.empty()
    progress.empty()
    st.session_state["trial_df"] = pd.concat(all_frames, ignore_index=True).drop_duplicates(subset=["nct_id", "target"]) if all_frames else pd.DataFrame()
    st.session_state["scan_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

trial_df = st.session_state.get("trial_df", pd.DataFrame())

if trial_df.empty:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Recent Target Activity</div>", unsafe_allow_html=True)
    st.markdown("<div class='small-note'>Run a focused scan or target basket scan to populate live ClinicalTrials.gov activity. This placeholder keeps the dashboard composed before the first query.</div>", unsafe_allow_html=True)
    q1, q2, q3, q4 = st.columns(4)
    with q1: quick_card("⌕", "Scan & Search", "Run clinical scans for targets or baskets")
    with q2: quick_card("◎", "Target Registry", "Manage targets, aliases and gene symbols")
    with q3: quick_card("▤", "Trial Explorer", "Explore trial records with filters")
    with q4: quick_card("⇩", "Exports", "Download normalized datasets")
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

metrics = target_metrics(trial_df)
scan_time = st.session_state.get("scan_timestamp", "")
active = trial_df[trial_df["overall_status"].isin(["RECRUITING", "ACTIVE_NOT_RECRUITING", "NOT_YET_RECRUITING", "ENROLLING_BY_INVITATION"])]

st.markdown("<div class='section-card'>", unsafe_allow_html=True)
st.markdown(f"<div class='section-title'>Layer 1 results <span class='subtle'>· last scan {scan_time}</span></div>", unsafe_allow_html=True)
m1, m2, m3, m4, m5 = st.columns(5)
with m1: metric_card("Trials", f"{trial_df['nct_id'].nunique():,}", "Unique NCT records", "▤", "purple")
with m2: metric_card("Sponsors", f"{trial_df['lead_sponsor'].nunique():,}", "Lead sponsor count", "♚", "blue")
with m3: metric_card("Enrollment", f"{int(trial_df['enrollment_count'].sum()):,}", "Listed enrollment", "◍", "teal")
with m4: metric_card("Active", f"{active['nct_id'].nunique():,}", "Recruiting, active, upcoming", "●", "green")
with m5: metric_card("Countries", f"{format_countries(trial_df['countries']):,}", "Listed trial countries", "◎", "orange")
st.markdown("</div>", unsafe_allow_html=True)

overview_tab, targets_tab, trials_tab, architecture_tab = st.tabs(["Executive View", "Target Heat", "Trial Evidence", "Architecture"])

with overview_tab:
    left, right = st.columns([1.25, .95], gap="medium")
    with left:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-title'>Capital heat by target</div>", unsafe_allow_html=True)
        if not metrics.empty:
            fig = px.bar(
                metrics.head(18), x="heat_score", y="target", orientation="h",
                hover_data=["active_trials", "recruiting_trials", "cumulative_enrollment", "sponsor_count", "late_phase_trials"],
                color="heat_score", color_continuous_scale=["#231547", "#9d4dff"],
            )
            fig.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(clean_plotly(fig, 520), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-title'>Trials by Phase</div>", unsafe_allow_html=True)
        phase_df = phase_distribution(trial_df)
        if not phase_df.empty:
            fig2 = px.pie(phase_df, names="phases", values="count", hole=.62, color_discrete_sequence=["#9d4dff", "#4f8cff", "#25d6b5", "#ff7a1a", "#bd6bd4", "#677085"])
            st.plotly_chart(clean_plotly(fig2, 312), use_container_width=True)
        st.markdown("<div class='section-title'>Status mix</div>", unsafe_allow_html=True)
        status_df = status_distribution(trial_df)
        if not status_df.empty:
            fig3 = px.bar(status_df, x="count", y="overall_status", orientation="h", color="count", color_continuous_scale=["#122345", "#4f8cff"])
            fig3.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(clean_plotly(fig3, 230), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

with targets_tab:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Money-flow table</div>", unsafe_allow_html=True)
    st.dataframe(style_metrics_table(metrics), use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

with trials_tab:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Trial-level evidence</div>", unsafe_allow_html=True)
    filter_cols = st.columns([1, 1, 1])
    with filter_cols[0]:
        target_filter = st.multiselect("Filter target", sorted(trial_df["target"].dropna().unique()), default=[])
    with filter_cols[1]:
        status_filter = st.multiselect("Filter status", sorted(trial_df["overall_status"].dropna().unique()), default=[])
    with filter_cols[2]:
        phase_filter = st.multiselect("Filter phase", sorted(trial_df["phases"].dropna().unique()), default=[])
    view_df = trial_df.copy()
    if target_filter: view_df = view_df[view_df["target"].isin(target_filter)]
    if status_filter: view_df = view_df[view_df["overall_status"].isin(status_filter)]
    if phase_filter: view_df = view_df[view_df["phases"].isin(phase_filter)]
    cols = ["target", "nct_id", "brief_title", "overall_status", "phases", "start_date", "primary_completion_date", "enrollment_count", "lead_sponsor", "collaborators", "conditions", "interventions", "countries", "site_count", "primary_outcomes"]
    st.dataframe(view_df[[c for c in cols if c in view_df.columns]], use_container_width=True, hide_index=True)
    st.download_button("Download normalized trial CSV", data=build_download(view_df), file_name=f"invenra_adc_layer1_trials_{datetime.now().strftime('%Y%m%d_%H%M')}.csv", mime="text/csv", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

with architecture_tab:
    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>Database-ready design</div>", unsafe_allow_html=True)
    st.markdown(
        """
- `src/clinicaltrials_client.py` is the replaceable API connector.
- `src/normalize.py` is the canonical flattening layer.
- `src/metrics.py` creates derived Layer 1 money-flow metrics.
- `data/adc_targets.csv` is the seed registry and can later become a `targets` table.
- Normalized trial records can later become `trials`, `trial_targets`, `sponsors`, `locations`, `interventions`, and `outcomes` tables.
- Streamlit is only the presentation layer, so the backend can later move to scheduled jobs, Postgres, Supabase, or a containerized API service.
"""
    )
    st.markdown("</div>", unsafe_allow_html=True)
