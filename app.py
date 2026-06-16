"""
AI Data Analyst Agent — Main Streamlit Application
===================================================
Upload CSV/XLSX datasets and interact with your data using
natural language powered by Google Gemini + OpenAI Codex + LangChain.

Tabs:
  📊 Dashboard     — KPIs, profiling, auto-charts
  💬 AI Chat       — Gemini natural language Q&A
  ⚡ Codex Lab     — OpenAI code generation + execution
  🔍 Deep Analysis — Correlations, outliers, data explorer
  📊 Power BI      — Power BI export package
  📄 Reports       — PDF & Excel downloads

Usage:
    streamlit run app.py
"""

import os
import sys
import streamlit as st

# ─── Path Setup ────────────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# ─── Streamlit Page Config ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Data Analyst Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://aistudio.google.com/",
        "About": "AI Data Analyst Agent — Gemini + Codex + Power BI + LangChain",
    },
)

# ─── Imports (after page config) ───────────────────────────────────────────────
import core.session_manager as sm
from ui.sidebar import render_sidebar
from ui.dashboard import render_dashboard, render_deep_analysis, render_reports, render_powerbi_tab
from ui.chat_interface import render_chat_interface
from ui.codex_lab import render_codex_lab


# ─── Load Custom CSS ───────────────────────────────────────────────────────────
def _load_css():
    css_path = os.path.join(ROOT, "ui", "styles.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ─── App Header ────────────────────────────────────────────────────────────────
def _render_header():
    dataset_info = sm.get("dataset_info")
    if dataset_info:
        ai_badge = ""
        if sm.get("agent"):
            ai_badge += '<span style="background:rgba(108,99,255,0.2);color:#6C63FF;border:1px solid rgba(108,99,255,0.4);padding:0.15rem 0.6rem;border-radius:100px;font-size:0.72rem;font-weight:600;margin-left:0.4rem;">🤖 Gemini</span>'
        if sm.get("codex_agent"):
            ai_badge += '<span style="background:rgba(255,107,157,0.2);color:#FF6B9D;border:1px solid rgba(255,107,157,0.4);padding:0.15rem 0.6rem;border-radius:100px;font-size:0.72rem;font-weight:600;margin-left:0.4rem;">⚡ Codex</span>'

        st.markdown(f"""
        <div style="display:flex; align-items:center; justify-content:space-between;
                    padding:0 0 1rem 0; border-bottom:1px solid rgba(108,99,255,0.15);
                    margin-bottom:1.5rem;">
            <div>
                <span style="font-size:0.78rem; color:#8C9BB9; text-transform:uppercase;
                             letter-spacing:0.1em;">AI Data Analyst Agent</span>
                <div style="display:flex; align-items:center; gap:0.5rem; margin-top:0.2rem;">
                    <h1 style="margin:0; font-size:1.6rem; font-weight:800;
                               background:linear-gradient(135deg,#6C63FF,#00D4AA);
                               -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                               background-clip:text;">
                        {dataset_info.filename}
                    </h1>
                    {ai_badge}
                </div>
            </div>
            <div style="display:flex; gap:1rem; align-items:center;">
                <div style="text-align:right;">
                    <div style="font-size:0.75rem; color:#8C9BB9;">Dataset</div>
                    <div style="font-size:0.9rem; color:#E0E6F1; font-weight:600;">
                        {dataset_info.num_rows:,} rows × {dataset_info.num_cols} cols
                    </div>
                </div>
                <div style="width:1px; height:40px; background:rgba(255,255,255,0.1);"></div>
                <div style="text-align:right;">
                    <div style="font-size:0.75rem; color:#8C9BB9;">Size</div>
                    <div style="font-size:0.9rem; color:#E0E6F1; font-weight:600;">
                        {dataset_info.file_size_mb} MB
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ─── Main Application ──────────────────────────────────────────────────────────
def main():
    sm.init_session()
    _load_css()
    render_sidebar()
    _render_header()

    # ── 6 Tabs ────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Dashboard",
        "💬 AI Chat",
        "⚡ Codex Lab",
        "🔍 Deep Analysis",
        "📊 Power BI",
        "📄 Reports",
    ])

    with tab1:
        render_dashboard()

    with tab2:
        render_chat_interface()

    with tab3:
        render_codex_lab()

    with tab4:
        render_deep_analysis()

    with tab5:
        render_powerbi_tab()

    with tab6:
        render_reports()


if __name__ == "__main__":
    main()
