"""
app.py — AI Data Analyst  |  Industry Dashboard
================================================
Multi-page navigation. Opens directly as a live dashboard.
Auto-loads sample sales data on first visit.
"""

import os, sys
import pandas as pd
import numpy as np
import streamlit as st
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
load_dotenv()

from utils.loader import load_dataframe, get_quick_stats
from utils.profiling import generate_profile
from utils.charts import (
    auto_suggest_charts, make_bar_chart, make_line_chart,
    make_pie_chart, make_scatter_plot, make_histogram, make_heatmap,
)
from utils.insights import generate_insights, generate_summary
from agents.data_agent import DataAnalystAgent
from reports.pdf_report import generate_pdf
from reports.excel_report import generate_excel

SAMPLE_PATH = os.path.join(ROOT, "data", "sample.csv")

# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Data Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# THEME
# ══════════════════════════════════════════════════════════════════════════════
def _css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

*, html, body { font-family:'Inter',sans-serif !important; box-sizing:border-box; }
.stApp { background:#F0F2F8 !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background:#1E2140 !important;
    border-right:none !important;
    box-shadow:4px 0 24px rgba(0,0,0,0.18);
    min-width:230px !important;
}
[data-testid="stSidebar"] * { color:#C8D6EF !important; }
[data-testid="stSidebar"] h3 {
    font-size:0.6rem !important; font-weight:800 !important;
    text-transform:uppercase !important; letter-spacing:0.15em !important;
    color:#556080 !important; margin:1.2rem 0 0.4rem 0 !important;
}

/* Nav button */
.nav-btn {
    display:flex; align-items:center; gap:10px;
    padding:0.65rem 1rem; border-radius:12px; margin-bottom:4px;
    cursor:pointer; transition:all 0.18s; font-size:0.87rem; font-weight:600;
    color:#A0AECB; text-decoration:none; border:none; background:none; width:100%;
}
.nav-btn:hover  { background:rgba(108,99,255,0.15); color:#A78BFA; }
.nav-btn.active { background:linear-gradient(135deg,#6C63FF,#8B7CF8) !important;
                  color:#FFFFFF !important; box-shadow:0 4px 14px rgba(108,99,255,0.4); }
.nav-icon { font-size:1.1rem; width:22px; text-align:center; }

/* ── Cards ── */
.card {
    background:#FFFFFF; border-radius:18px;
    border:1px solid #E8ECF5; padding:1.4rem 1.5rem;
    box-shadow:0 2px 12px rgba(0,0,0,0.05); margin-bottom:1rem;
}
.card-sm { padding:1rem 1.2rem; border-radius:14px; }

/* ── KPI ── */
.kpi {
    background:#FFFFFF; border-radius:18px; border:1px solid #E8ECF5;
    padding:1.3rem 1.1rem; text-align:center; position:relative; overflow:hidden;
    box-shadow:0 2px 10px rgba(0,0,0,0.05); transition:all 0.22s;
}
.kpi::before { content:''; position:absolute; top:0; left:0; right:0; height:3px; }
.kpi.purple::before { background:linear-gradient(90deg,#6C63FF,#8B7CF8); }
.kpi.green::before  { background:linear-gradient(90deg,#00B894,#00CEC9); }
.kpi.orange::before { background:linear-gradient(90deg,#F9CA24,#F0932B); }
.kpi.red::before    { background:linear-gradient(90deg,#FF6B6B,#FD79A8); }
.kpi.blue::before   { background:linear-gradient(90deg,#74B9FF,#4ECDC4); }
.kpi:hover          { transform:translateY(-3px); box-shadow:0 10px 28px rgba(108,99,255,0.14); }
.kpi-lbl  { font-size:0.66rem; color:#A0AEC0; font-weight:700; text-transform:uppercase;
            letter-spacing:0.1em; margin-bottom:8px; }
.kpi-val  { font-size:1.7rem; font-weight:900; line-height:1.1; color:#2D3748; }
.kpi-sub  { font-size:0.72rem; color:#A0AEC0; margin-top:5px; }

/* ── Page header ── */
.page-header {
    background:linear-gradient(135deg,#6C63FF 0%,#8B7CF8 60%,#00B894 100%);
    border-radius:20px; padding:1.6rem 2rem; margin-bottom:1.5rem;
    position:relative; overflow:hidden;
    box-shadow:0 6px 28px rgba(108,99,255,0.28);
    display:flex; align-items:center; justify-content:space-between;
}
.page-header::after {
    content:''; position:absolute; right:-40px; top:-40px;
    width:180px; height:180px; border-radius:50%;
    background:rgba(255,255,255,0.07);
}
.ph-title { font-size:1.5rem; font-weight:900; color:#FFFFFF; margin:0; }
.ph-sub   { font-size:0.85rem; color:rgba(255,255,255,0.78); margin-top:4px; }
.ph-badge {
    background:rgba(255,255,255,0.18); border:1px solid rgba(255,255,255,0.3);
    border-radius:100px; padding:0.35rem 1rem;
    font-size:0.78rem; font-weight:700; color:#FFFFFF;
    display:flex; align-items:center; gap:6px;
}
.ph-dot { width:8px; height:8px; background:#A8F5D8; border-radius:50%;
          box-shadow:0 0 6px #A8F5D8; flex-shrink:0; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background:#FFFFFF; border-radius:14px; padding:4px; gap:3px;
    border:1px solid #E2E8F0; box-shadow:0 2px 8px rgba(0,0,0,0.05);
}
.stTabs [data-baseweb="tab"] {
    border-radius:10px; color:#718096; font-weight:600;
    font-size:0.82rem; padding:8px 16px; transition:all 0.2s;
}
.stTabs [aria-selected="true"] {
    background:linear-gradient(135deg,#6C63FF,#8B7CF8) !important;
    color:#FFFFFF !important; font-weight:700 !important;
    box-shadow:0 3px 12px rgba(108,99,255,0.3);
}
.stTabs [data-baseweb="tab-panel"] { padding-top:1.2rem; }

/* ── Chat ── */
.bubble-user {
    background:linear-gradient(135deg,#EEF0FF,#E8F4FF);
    border:1px solid #C3B8FF; border-radius:16px 16px 4px 16px;
    padding:0.9rem 1.1rem; margin:0.5rem 0;
}
.bubble-ai {
    background:#FFFFFF; border:1px solid #E2E8F0;
    border-radius:16px 16px 16px 4px; padding:0.9rem 1.1rem;
    margin:0.5rem 0; box-shadow:0 2px 8px rgba(0,0,0,0.04);
}
.bubble-role { font-size:0.65rem; font-weight:800; text-transform:uppercase;
               letter-spacing:0.1em; margin-bottom:5px; }
.bubble-user .bubble-role { color:#6C63FF; }
.bubble-ai   .bubble-role { color:#00B894; }

/* ── Progress ── */
.prog { background:#EDF2F7; border-radius:100px; height:7px; overflow:hidden; }
.prog-fill { height:100%; border-radius:100px; }

/* ── Buttons ── */
.stButton > button {
    background:linear-gradient(135deg,#6C63FF,#8B7CF8) !important;
    color:#FFFFFF !important; border:none !important; border-radius:10px !important;
    font-weight:700 !important; font-size:0.83rem !important;
    transition:all 0.2s !important;
    box-shadow:0 3px 10px rgba(108,99,255,0.25) !important;
}
.stButton > button:hover {
    transform:translateY(-1px) !important;
    box-shadow:0 6px 18px rgba(108,99,255,0.38) !important;
}

/* ── Inputs ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background:#F8F9FC !important; border:1.5px solid #E2E8F0 !important;
    border-radius:10px !important; color:#2D3748 !important; font-size:0.88rem !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color:#6C63FF !important;
    box-shadow:0 0 0 3px rgba(108,99,255,0.1) !important;
}

/* ── DataFrames ── */
.stDataFrame { border-radius:12px !important; overflow:hidden !important;
    border:1px solid #E2E8F0 !important;
    box-shadow:0 2px 8px rgba(0,0,0,0.04) !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width:5px; height:5px; }
::-webkit-scrollbar-track { background:#F4F6FB; }
::-webkit-scrollbar-thumb { background:#C3B8FF; border-radius:100px; }

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background:#F8F9FC; border:2px dashed #C3B8FF; border-radius:12px;
}

/* ── Metric ── */
[data-testid="stMetric"] {
    background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px;
    padding:1rem; box-shadow:0 1px 4px rgba(0,0,0,0.04);
}

/* hide default streamlit chrome */
#MainMenu, footer, header { visibility:hidden; }

/* hide sidebar collapse/expand arrow button */
[data-testid="collapsedControl"],
button[kind="header"],
[data-testid="stSidebarCollapseButton"] { display:none !important; }

/* hide top-right deploy / share toolbar */
[data-testid="stToolbar"],
[data-testid="stDecoration"],
.stDeployButton,
[data-testid="stAppDeployButton"] { display:none !important; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
def _init():
    defaults = {
        "df": None, "info": None, "profile": None, "agent": None,
        "chat": [], "insights": None, "summary": None,
        "charts": None, "last_file": None, "sample": False,
        "page": "Overview",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _load(file_obj, name: str):
    df, info, err = load_dataframe(file_obj, override_name=name)
    if err:
        return err
    profile = generate_profile(df)
    st.session_state.df      = df
    st.session_state.info    = info
    st.session_state.profile = profile
    st.session_state.last_file = name
    st.session_state.chat    = []
    st.session_state.insights = None
    st.session_state.summary  = None
    st.session_state.charts   = None
    st.session_state.agent = DataAnalystAgent(df=df, profile=profile, info=info)
    return None


def _auto_sample():
    if st.session_state.df is None and os.path.exists(SAMPLE_PATH):
        with open(SAMPLE_PATH, "rb") as f:
            err = _load(f, "sample_sales_data.csv")
        if not err:
            st.session_state.sample = True


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR NAVIGATION
# ══════════════════════════════════════════════════════════════════════════════
PAGES = [
    ("📊", "Overview"),
    ("💬", "AI Chat"),
    ("📈", "Charts"),
    ("💡", "Insights"),
    ("📄", "Reports"),
    ("🔍", "Explorer"),
]

def _sidebar():
    with st.sidebar:
        # Brand
        st.markdown("""
        <div style="padding:1.2rem 0 1.4rem 0; border-bottom:1px solid rgba(255,255,255,0.08);">
            <div style="display:flex;align-items:center;gap:11px;">
                <div style="width:42px;height:42px;border-radius:12px;
                            background:linear-gradient(135deg,#6C63FF,#00B894);
                            display:flex;align-items:center;justify-content:center;
                            font-size:1.25rem;box-shadow:0 4px 14px rgba(108,99,255,0.45);">
                    📊
                </div>
                <div>
                    <div style="font-size:0.92rem;font-weight:800;color:#E2E8F0;">AI Data Analyst</div>
                    <div style="font-size:0.68rem;color:#556080;margin-top:1px;">Industry Dashboard</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Navigation
        st.markdown("### NAVIGATION")
        for icon, name in PAGES:
            active = st.session_state.page == name
            cls = "nav-btn active" if active else "nav-btn"
            if st.button(f"{icon}  {name}", key=f"nav_{name}", width='stretch'):
                st.session_state.page = name
                st.rerun()

        # Dataset
        st.markdown("### DATASET")
        if st.session_state.sample:
            st.markdown("""
            <div style="background:rgba(246,173,85,0.12);border:1px solid rgba(246,173,85,0.3);
                        border-radius:10px;padding:0.5rem 0.7rem;font-size:0.73rem;color:#F6AD55;
                        margin-bottom:0.6rem;">
                📌 Demo data — upload yours below
            </div>""", unsafe_allow_html=True)

        up = st.file_uploader("Upload CSV / Excel", type=["csv","xlsx","xls"],
                               label_visibility="collapsed")
        if up and up.name != st.session_state.last_file:
            with st.spinner("Loading…"):
                err = _load(up, up.name)
            if err:
                st.error(err)
            else:
                st.session_state.sample = False
                st.success(f"✅ {up.name}")
                st.rerun()

        # Dataset card
        if st.session_state.info:
            info = st.session_state.info
            q = st.session_state.profile.get("quality_score", 0)
            qc = "#00B894" if q >= 80 else "#F6AD55" if q >= 60 else "#FC8181"
            st.markdown(f"""
            <div style="background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.08);
                        border-radius:12px;padding:0.9rem 1rem;margin-top:0.6rem;">
                <div style="font-size:0.72rem;font-weight:700;color:#A78BFA;margin-bottom:8px;
                            overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
                    📄 {info.filename}
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:5px 10px;font-size:0.75rem;">
                    <span style="color:#556080;">Rows</span>
                    <span style="color:#C8D6EF;font-weight:700;">{info.num_rows:,}</span>
                    <span style="color:#556080;">Columns</span>
                    <span style="color:#C8D6EF;font-weight:700;">{info.num_cols}</span>
                    <span style="color:#556080;">Quality</span>
                    <span style="color:{qc};font-weight:700;">{q}/100</span>
                </div>
                <div style="margin-top:8px;">
                    <div class="prog">
                        <div class="prog-fill" style="width:{q}%;background:{qc};"></div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # Clear
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🗑️  Clear & Reset", width='stretch', key="clr"):
            st.session_state.clear()
            st.rerun()

        # Footer
        st.markdown("""
        <div style="position:absolute;bottom:1rem;left:0;right:0;text-align:center;">
            <div style="font-size:0.65rem;color:#2D3748;">
                AI Data Analyst © 2024
            </div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE HEADER
# ══════════════════════════════════════════════════════════════════════════════
def _header(icon, title, subtitle, info=None):
    badge_html = ""
    if info:
        badge_html = f"""
        <div class="ph-badge">
            <div class="ph-dot"></div>
            {info.filename} · {info.num_rows:,} rows
        </div>"""
    st.markdown(f"""
    <div class="page-header">
        <div>
            <div class="ph-title">{icon} {title}</div>
            <div class="ph-sub">{subtitle}</div>
        </div>
        {badge_html}
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
def page_overview():
    df, info, profile = st.session_state.df, st.session_state.info, st.session_state.profile
    _header("📊", "Overview Dashboard", "Key metrics, data quality, and auto-generated charts", info)

    # ── KPI row ───────────────────────────────────────────────────────────────
    stats = get_quick_stats(df, info)
    st_items = list(stats.items())[:5]
    colors = ["purple", "green", "orange", "red", "blue"]

    has_sales  = "sales"  in df.columns
    has_profit = "profit" in df.columns
    has_qty    = "quantity" in df.columns

    kpi_items = []
    if has_sales:
        kpi_items.append(("💰 Total Sales",   f"${df['sales'].sum():,.0f}",  "purple",
                          f"Avg ${df['sales'].mean():,.0f} per order"))
    if has_profit:
        kpi_items.append(("📈 Total Profit",  f"${df['profit'].sum():,.0f}", "green",
                          f"Margin {df['profit'].sum()/df['sales'].sum()*100:.1f}%" if has_sales else ""))
    if has_qty:
        kpi_items.append(("📦 Total Units",   f"{df['quantity'].sum():,}",   "blue",
                          f"Avg {df['quantity'].mean():.1f} per order"))
    kpi_items.append(("📋 Records",        f"{len(df):,}",                "orange",
                      f"{info.num_cols} columns"))
    kpi_items.append(("✅ Quality Score",  f"{profile.get('quality_score',0)}/100", "purple",
                      "Data integrity rating"))

    cols = st.columns(len(kpi_items))
    for i, (label, value, color, sub) in enumerate(kpi_items[:5]):
        with cols[i]:
            st.markdown(f"""
            <div class="kpi {color}">
                <div class="kpi-lbl">{label}</div>
                <div class="kpi-val">{value}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Auto Charts ───────────────────────────────────────────────────────────
    if st.session_state.charts is None:
        with st.spinner("Generating charts…"):
            st.session_state.charts = auto_suggest_charts(df, info) or []

    charts = st.session_state.charts
    if charts:
        for i in range(0, min(len(charts), 6), 2):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f'<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                _, fig = charts[i]
                st.plotly_chart(fig, width='stretch', key=f"ov_{i}")
                st.markdown('</div>', unsafe_allow_html=True)
            if i + 1 < len(charts):
                with c2:
                    st.markdown(f'<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                    _, fig2 = charts[i+1]
                    st.plotly_chart(fig2, width='stretch', key=f"ov_{i+1}")
                    st.markdown('</div>', unsafe_allow_html=True)

    # ── Data Preview ─────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**📋 Data Preview** — first 50 rows")
        st.dataframe(df.head(50), width='stretch', height=280)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**📊 Numeric Statistics**")
        if info.numeric_cols:
            st.dataframe(
                df[info.numeric_cols].describe().round(2),
                width='stretch', height=280,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    # ── Quality Breakdown ─────────────────────────────────────────────────────
    breakdown = profile.get("quality_breakdown", {})
    if breakdown:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**✅ Data Quality Breakdown**")
        qc = st.columns(4)
        for i, (dim, pts) in enumerate(breakdown.items()):
            pct = pts / 25 * 100
            bc = "#00B894" if pct >= 80 else "#F6AD55" if pct >= 60 else "#FC8181"
            with qc[i]:
                st.markdown(f"""
                <div style="background:#F8F9FC;border-radius:12px;padding:1rem;text-align:center;
                            border:1px solid #EDF2F7;">
                    <div style="font-size:0.65rem;color:#A0AEC0;font-weight:700;
                                text-transform:uppercase;letter-spacing:0.08em;margin-bottom:6px;">{dim}</div>
                    <div style="font-size:1.4rem;font-weight:900;color:{bc};">
                        {pts:.0f}<span style="font-size:0.75rem;color:#CBD5E0;">/25</span>
                    </div>
                    <div class="prog" style="margin-top:8px;">
                        <div class="prog-fill" style="width:{pct:.0f}%;background:{bc};"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — AI CHAT
# ══════════════════════════════════════════════════════════════════════════════
def page_chat():
    df = st.session_state.df
    _header("💬", "AI Chat Analyst", "Ask questions about your data in plain English")

    # Status dot — engine ready indicator (no badge text)
    st.markdown("""
    <div style="display:inline-flex;align-items:center;gap:8px;
                background:#F0FFF4;border:1px solid #9AE6B4;border-radius:100px;
                padding:0.3rem 1rem;margin-bottom:1.2rem;">
        <span style="width:7px;height:7px;background:#38A169;border-radius:50%;
                     box-shadow:0 0 5px #38A169;"></span>
        <span style="font-size:0.76rem;font-weight:700;color:#276749;">Analysis Engine · Ready</span>
    </div>
    """, unsafe_allow_html=True)

    # Quick questions
    with st.expander("💡 **Quick Questions** — click any to ask instantly", expanded=True):
        qs = [
            "Give me a complete summary",
            "Show top 10 by sales",
            "What is average profit?",
            "Are there any outliers?",
            "Show missing values",
            "What correlations exist?",
            "Group by category, show total sales",
            "Which region has highest sales?",
            "Show distribution of profit",
            "Bottom 5 by profit",
        ]
        r1, r2 = st.columns(5), st.columns(5)
        for i, q in enumerate(qs[:5]):
            with r1[i]:
                if st.button(q, key=f"q_{i}", width='stretch'):
                    st.session_state._pq = q
        for i, q in enumerate(qs[5:10]):
            with r2[i]:
                if st.button(q, key=f"q2_{i}", width='stretch'):
                    st.session_state._pq = q

    # Chat history
    chat_container = st.container()
    with chat_container:
        if not st.session_state.chat:
            st.markdown("""
            <div class="card" style="text-align:center;padding:2.5rem;">
                <div style="font-size:2.2rem;margin-bottom:0.8rem;">💬</div>
                <div style="font-size:1rem;font-weight:700;color:#2D3748;margin-bottom:0.4rem;">
                    Start a conversation
                </div>
                <div style="font-size:0.85rem;color:#718096;max-width:360px;margin:0 auto;line-height:1.7;">
                    Click a quick question above or type below.<br>
                    Try <em>"Show top 5 categories by sales"</em>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for msg in st.session_state.chat:
                if msg["role"] == "user":
                    st.markdown(
                        f'<div class="bubble-user">'
                        f'<div class="bubble-role">👤 You</div>{msg["content"]}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="bubble-ai">'
                        f'<div class="bubble-role">🤖 AI Analyst</div>{msg["content"]}</div>',
                        unsafe_allow_html=True,
                    )
                    if msg.get("result_text"):
                        st.markdown(msg["result_text"])
                    if msg.get("chart"):
                        st.plotly_chart(msg["chart"], width='stretch',
                                        key=f"cc_{id(msg)}")
                    if msg.get("code"):
                        with st.expander("🔍 View generated code"):
                            st.code(msg["code"], language="python")

    # Input
    st.markdown("<br>", unsafe_allow_html=True)
    i1, i2, i3 = st.columns([6, 1, 1])
    with i1:
        question = st.text_input("Ask", placeholder="e.g. What are the top 5 products by sales?",
                                  key="chat_q", label_visibility="collapsed")
    with i2:
        send = st.button("Send ➤", width='stretch')
    with i3:
        if st.button("Clear 🗑️", width='stretch', key="clr_chat"):
            st.session_state.chat = []
            if st.session_state.agent:
                st.session_state.agent.clear_memory()
            st.rerun()

    pending = st.session_state.pop("_pq", None)
    ask = pending or (question if send and question else None)
    if ask and st.session_state.agent:
        st.session_state.chat.append({"role": "user", "content": ask})
        with st.spinner("Analysing…"):
            r = st.session_state.agent.analyze(ask)
        st.session_state.chat.append({
            "role": "ai", "content": r.get("text",""),
            "result_text": r.get("result_text",""),
            "code": r.get("code"), "chart": r.get("chart"),
        })
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — CHARTS
# ══════════════════════════════════════════════════════════════════════════════
def page_charts():
    df, info, profile = st.session_state.df, st.session_state.info, st.session_state.profile
    _header("📈", "Chart Builder", "Build any chart interactively — 6 chart types supported", info)

    tab_builder, tab_gallery = st.tabs(["🛠️ Chart Builder", "🖼️ Auto Gallery"])

    with tab_builder:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            chart_type = st.selectbox("Chart Type", [
                "Bar Chart","Line Chart","Pie Chart",
                "Scatter Plot","Histogram","Heatmap"
            ], key="ct")
        with c2:
            x_col = st.selectbox("X Axis / Column", df.columns.tolist(), key="cx")
        with c3:
            y_opts = ["— None —"] + info.numeric_cols
            y_col  = st.selectbox("Y Axis / Metric", y_opts, key="cy")
        with c4:
            if chart_type == "Scatter Plot":
                color_col = st.selectbox("Colour By", ["— None —"] + info.categorical_cols, key="cclr")
                top_n = 15
            elif chart_type in ("Bar Chart","Pie Chart"):
                top_n = st.slider("Top N", 5, 30, 10, key="cn")
                color_col = None
            else:
                st.empty()
                top_n, color_col = 10, None
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("📊 Generate Chart", key="gen_chart"):
            y = None if y_col == "— None —" else y_col
            try:
                with st.spinner("Building…"):
                    if chart_type == "Bar Chart":
                        fig = make_bar_chart(df, x_col, y, top_n=top_n, horizontal=True)
                    elif chart_type == "Line Chart":
                        ys = [y] if y else info.numeric_cols[:2]
                        fig = make_line_chart(df, x_col, ys)
                    elif chart_type == "Pie Chart":
                        fig = make_pie_chart(df, x_col, top_n=top_n)
                    elif chart_type == "Scatter Plot":
                        y = y or (info.numeric_cols[1] if len(info.numeric_cols) > 1 else info.numeric_cols[0])
                        clr = None if (not color_col or color_col == "— None —") else color_col
                        fig = make_scatter_plot(df, x_col, y, color_col=clr)
                    elif chart_type == "Histogram":
                        fig = make_histogram(df, x_col)
                    elif chart_type == "Heatmap":
                        fig = make_heatmap(df, corr_dict=profile.get("correlation"))
                st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                st.plotly_chart(fig, width='stretch', key="chart_out")
                st.markdown("</div>", unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Chart error: {e}")

    with tab_gallery:
        # Category vs metric
        if info.categorical_cols and info.numeric_cols:
            gc1, gc2 = st.columns(2)
            with gc1:
                sel_cat = st.selectbox("Category", info.categorical_cols, key="gc_cat")
            with gc2:
                sel_num = st.selectbox("Metric", info.numeric_cols, key="gc_num")
            gc3, gc4 = st.columns(2)
            with gc3:
                st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                fig = make_bar_chart(df, sel_cat, sel_num, top_n=12, horizontal=True)
                st.plotly_chart(fig, width='stretch', key="gal_bar")
                st.markdown("</div>", unsafe_allow_html=True)
            with gc4:
                st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                fig = make_pie_chart(df, sel_cat, top_n=8)
                st.plotly_chart(fig, width='stretch', key="gal_pie")
                st.markdown("</div>", unsafe_allow_html=True)

        # Heatmap + Scatter
        if len(info.numeric_cols) >= 2:
            hc1, hc2 = st.columns(2)
            with hc1:
                st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                fig = make_heatmap(df, corr_dict=profile.get("correlation"))
                st.plotly_chart(fig, width='stretch', key="gal_heat")
                st.markdown("</div>", unsafe_allow_html=True)
            with hc2:
                st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                clr2 = info.categorical_cols[0] if info.categorical_cols else None
                fig = make_scatter_plot(df, info.numeric_cols[0], info.numeric_cols[1], color_col=clr2)
                st.plotly_chart(fig, width='stretch', key="gal_sc")
                st.markdown("</div>", unsafe_allow_html=True)

        # Distributions
        if info.numeric_cols:
            st.markdown("**📊 Numeric Distributions**")
            dc = st.columns(min(3, len(info.numeric_cols)))
            for i, col in enumerate(info.numeric_cols[:6]):
                with dc[i % 3]:
                    st.markdown('<div class="card" style="padding:1rem;">', unsafe_allow_html=True)
                    fig = make_histogram(df, col)
                    st.plotly_chart(fig, width='stretch', key=f"dist_{col}")
                    st.markdown("</div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — INSIGHTS
# ══════════════════════════════════════════════════════════════════════════════
def page_insights():
    df, profile = st.session_state.df, st.session_state.profile
    _header("💡", "Business Insights", "Auto-generated statistical insights from your dataset", st.session_state.info)

    ic1, ic2 = st.columns([4, 1])
    with ic2:
        if st.button("🔄 Regenerate", width='stretch', key="regen"):
            st.session_state.insights = None
            st.session_state.summary  = None

    if st.session_state.insights is None:
        with st.spinner("Analysing dataset…"):
            st.session_state.insights = generate_insights(df, profile)
            st.session_state.summary  = generate_summary(df, profile)

    # Key metric cards
    num_stats = profile.get("numeric_stats", {})
    if num_stats:
        mc = st.columns(min(4, len(num_stats)))
        colors2 = ["purple","green","orange","blue"]
        for i, (col, s) in enumerate(list(num_stats.items())[:4]):
            with mc[i]:
                st.markdown(f"""
                <div class="kpi {colors2[i%4]}">
                    <div class="kpi-lbl">Avg {col}</div>
                    <div class="kpi-val">{s['mean']:,.1f}</div>
                    <div class="kpi-sub">Min {s['min']:,.1f} · Max {s['max']:,.1f}</div>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    # Summary
    if st.session_state.summary:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#EEF0FF,#E8F9F5);
                    border:1px solid #C3B8FF;border-radius:16px;
                    padding:1.2rem 1.6rem;margin-bottom:1.5rem;">
            <div style="font-size:0.63rem;color:#6C63FF;font-weight:800;
                        text-transform:uppercase;letter-spacing:0.12em;margin-bottom:7px;">
                📋 Executive Summary
            </div>
            <div style="color:#2D3748;font-size:0.93rem;line-height:1.85;">
                {st.session_state.summary}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Insights body
    if st.session_state.insights:
        st.markdown(
            '<div class="card" style="padding:1.5rem 2rem;">'
            + st.session_state.insights +
            "</div>",
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — REPORTS
# ══════════════════════════════════════════════════════════════════════════════
def page_reports():
    df, info, profile = st.session_state.df, st.session_state.info, st.session_state.profile
    _header("📄", "Report Generator", "Download professional PDF and Excel reports", info)

    if st.session_state.insights is None:
        with st.spinner("Preparing insights…"):
            st.session_state.insights = generate_insights(df, profile)
            st.session_state.summary  = generate_summary(df, profile)

    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("""
        <div class="card">
            <div style="font-size:2rem;margin-bottom:0.7rem;">📕</div>
            <div style="font-size:1rem;font-weight:800;color:#2D3748;margin-bottom:8px;">PDF Report</div>
            <div style="font-size:0.82rem;color:#718096;line-height:1.9;">
                ✔ Cover page with KPI summary<br>
                ✔ Dataset profile and statistics<br>
                ✔ AI business insights (7 sections)<br>
                ✔ Correlation analysis<br>
                ✔ Data preview table
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📥 Generate PDF Report", key="pdf_btn", width='stretch'):
            with st.spinner("Building PDF…"):
                try:
                    b = generate_pdf(df, info, profile,
                                     insights_text=st.session_state.insights or "",
                                     summary_text=st.session_state.summary or "")
                    st.download_button("⬇️ Download PDF", b,
                                       file_name=f"AI_Report_{info.filename}.pdf",
                                       mime="application/pdf", width='stretch')
                    st.success("✅ PDF ready!")
                except Exception as e:
                    st.error(f"PDF error: {e}")

    with rc2:
        st.markdown("""
        <div class="card">
            <div style="font-size:2rem;margin-bottom:0.7rem;">📗</div>
            <div style="font-size:1rem;font-weight:800;color:#2D3748;margin-bottom:8px;">Excel Report</div>
            <div style="font-size:0.82rem;color:#718096;line-height:1.9;">
                ✔ KPI summary sheet<br>
                ✔ Numeric statistics sheet<br>
                ✔ Correlation matrix sheet<br>
                ✔ Category breakdown sheet<br>
                ✔ Raw data + AI insights
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📥 Generate Excel Report", key="xl_btn", width='stretch'):
            with st.spinner("Building Excel…"):
                try:
                    b = generate_excel(df, info, profile,
                                       insights_text=st.session_state.insights or "",
                                       summary_text=st.session_state.summary or "")
                    st.download_button("⬇️ Download Excel", b,
                                       file_name=f"AI_Report_{info.filename}.xlsx",
                                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                       width='stretch')
                    st.success("✅ Excel ready!")
                except Exception as e:
                    st.error(f"Excel error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — EXPLORER
# ══════════════════════════════════════════════════════════════════════════════
def page_explorer():
    df, info = st.session_state.df, st.session_state.info
    _header("🔍", "Data Explorer", "Filter, sort, and slice your data interactively", info)

    # Filter controls
    with st.expander("🔧 **Filters & Sort**", expanded=True):
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            filter_col = st.selectbox("Filter by column", ["— None —"] + df.columns.tolist(), key="ex_fc")
        with fc2:
            sort_col = st.selectbox("Sort by", ["— None —"] + df.columns.tolist(), key="ex_sc")
        with fc3:
            sort_asc = st.checkbox("Ascending ↑", True, key="ex_asc")

        filtered = df.copy()
        if filter_col != "— None —":
            col = filter_col
            if col in info.numeric_cols:
                lo, hi = float(df[col].min()), float(df[col].max())
                if lo < hi:
                    rng = st.slider(f"{col}", lo, hi, (lo, hi), key=f"ex_rng")
                    filtered = filtered[filtered[col].between(rng[0], rng[1])]
            else:
                opts = sorted(df[col].dropna().unique().tolist())
                sel  = st.multiselect(f"{col} values", opts, default=opts, key="ex_ms")
                if sel:
                    filtered = filtered[filtered[col].isin(sel)]

        if sort_col != "— None —":
            filtered = filtered.sort_values(sort_col, ascending=sort_asc)

        max_rows = min(500, len(filtered))
        show_n = st.slider("Rows to display", 10, max_rows, min(100, max_rows), key="ex_nr")

    # Stats bar
    delta = len(filtered) - len(df)
    st.markdown(f"""
    <div style="display:flex;gap:1.5rem;align-items:center;margin-bottom:1rem;flex-wrap:wrap;">
        <span style="font-size:0.85rem;color:#718096;">
            Showing <b style="color:#6C63FF;">{min(show_n, len(filtered)):,}</b>
            of <b style="color:#2D3748;">{len(filtered):,}</b> filtered rows
            <span style="color:#A0AEC0;">(total {len(df):,})</span>
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.dataframe(filtered.head(show_n), width='stretch', height=400)

    # Tabs for deeper analysis
    et1, et2, et3 = st.tabs(["📊 Filtered Statistics", "🏷️ Category Breakdown", "📈 Quick Chart"])

    with et1:
        if info.numeric_cols:
            st.dataframe(filtered[info.numeric_cols].describe().round(3), width='stretch')

    with et2:
        if info.categorical_cols:
            xc1, xc2 = st.columns([1, 2])
            with xc1:
                cat_sel = st.selectbox("Column", info.categorical_cols, key="ex_cat")
            vc = filtered[cat_sel].value_counts().reset_index()
            vc.columns = [cat_sel, "Count"]
            vc["Share %"] = (vc["Count"] / len(filtered) * 100).round(1)
            with xc1:
                st.dataframe(vc.head(20), width='stretch', hide_index=True)
            with xc2:
                fig = make_pie_chart(filtered, cat_sel, top_n=10)
                st.plotly_chart(fig, width='stretch', key="ex_pie")

    with et3:
        if info.categorical_cols and info.numeric_cols:
            qc1, qc2 = st.columns(2)
            with qc1:
                qcat = st.selectbox("Category", info.categorical_cols, key="ex_qcat")
            with qc2:
                qnum = st.selectbox("Metric", info.numeric_cols, key="ex_qnum")
            fig = make_bar_chart(filtered, qcat, qnum, top_n=15, horizontal=True)
            st.plotly_chart(fig, width='stretch', key="ex_bar")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    _init()
    _css()
    _auto_sample()
    _sidebar()

    if st.session_state.df is None:
        st.info("⚠️ Could not load sample data. Please upload a file from the sidebar.")
        return

    page = st.session_state.page
    if page == "Overview":      page_overview()
    elif page == "AI Chat":     page_chat()
    elif page == "Charts":      page_charts()
    elif page == "Insights":    page_insights()
    elif page == "Reports":     page_reports()
    elif page == "Explorer":    page_explorer()


if __name__ == "__main__":
    main()
