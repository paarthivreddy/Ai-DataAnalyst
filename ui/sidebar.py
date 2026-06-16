"""
Sidebar UI components for file upload, API key input, and session controls.
"""

import streamlit as st
import core.session_manager as sm
from core.data_loader import DataLoader
from core.data_profiler import DataProfiler
from core.kpi_engine import KPIEngine
from visualizations.auto_viz import AutoViz
from ai.gemini_agent import GeminiDataAgent
from ai.insight_engine import InsightEngine
from config.settings import APP_NAME, APP_ICON


def render_sidebar():
    """Render the complete sidebar with upload, API key, and controls."""
    with st.sidebar:
        # ─── Logo & Title ──────────────────────────────────────────────────
        st.markdown(f"""
        <div style="text-align:center; padding: 1rem 0 0.5rem;">
            <div style="font-size:2.8rem;">{APP_ICON}</div>
            <div style="font-size:1.1rem; font-weight:700;
                        background: linear-gradient(135deg, #6C63FF, #00D4AA);
                        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                        background-clip: text;">
                {APP_NAME}
            </div>
            <div style="font-size:0.75rem; color:#8C9BB9; margin-top:0.2rem;">
                Gemini · Codex · Power BI · LangChain
            </div>
        </div>
        <hr style="border-color:rgba(108,99,255,0.25); margin:0.8rem 0;">
        """, unsafe_allow_html=True)

        # ─── Gemini API Key ────────────────────────────────────────────────
        st.markdown("#### 🔑 Gemini API Key")
        api_key = st.text_input(
            "API Key",
            type="password",
            value=sm.get("api_key") or "",
            placeholder="AIza...",
            label_visibility="collapsed",
            help="Get your free key at https://aistudio.google.com/",
            key="api_key_input",
        )
        if api_key:
            sm.set("api_key", api_key)
            st.markdown('<div style="color:#00D4AA; font-size:0.8rem;">✅ API key set</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                '<div style="color:#FFB347; font-size:0.8rem;">⚠️ Required for AI features</div>',
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='border-color:rgba(255,255,255,0.07);'>", unsafe_allow_html=True)

        # ─── OpenAI API Key (for Codex) ───────────────────────────────────────
        st.markdown("#### ⚡ OpenAI API Key (Codex)")
        openai_key = st.text_input(
            "OpenAI Key",
            type="password",
            value=sm.get("openai_api_key") or "",
            placeholder="sk-...",
            label_visibility="collapsed",
            help="Get your key at https://platform.openai.com/api-keys",
            key="openai_key_input",
        )
        if openai_key:
            sm.set("openai_api_key", openai_key)
            st.markdown('<div style="color:#FF6B9D; font-size:0.8rem;">✅ OpenAI key set</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                '<div style="color:#4a5568; font-size:0.8rem;">Optional — for Codex Code Lab</div>',
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='border-color:rgba(255,255,255,0.07);'>", unsafe_allow_html=True)

        # ─── File Upload ───────────────────────────────────────────────────
        st.markdown("#### 📂 Upload Dataset")
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["csv", "xlsx", "xls"],
            label_visibility="collapsed",
            help="Supports CSV, XLSX, XLS up to 50 MB",
        )

        if uploaded_file is not None:
            _handle_file_upload(uploaded_file)

        # ─── Dataset Info ──────────────────────────────────────────────────
        dataset_info = sm.get("dataset_info")
        if dataset_info:
            st.markdown("<hr style='border-color:rgba(255,255,255,0.07);'>", unsafe_allow_html=True)
            st.markdown("#### 📋 Dataset Info")
            _render_dataset_info(dataset_info)

            # ─── Run Analysis Button ───────────────────────────────────────
            if not sm.get("analysis_done"):
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("🚀 Run AI Analysis", use_container_width=True, type="primary"):
                    _run_ai_analysis(dataset_info)
            else:
                st.markdown(
                    '<div style="background:rgba(0,212,170,0.1); border:1px solid rgba(0,212,170,0.3); '
                    'border-radius:8px; padding:0.5rem; text-align:center; color:#00D4AA; font-size:0.85rem;">'
                    '✅ Analysis Complete</div>',
                    unsafe_allow_html=True,
                )

        # ─── Session Controls ──────────────────────────────────────────────
        st.markdown("<hr style='border-color:rgba(255,255,255,0.07);'>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ Reset", use_container_width=True, help="Clear all data and start fresh"):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
        with col2:
            if st.button("💬 Clear Chat", use_container_width=True, help="Clear chat history"):
                sm.set("chat_history", [])
                agent = sm.get("agent")
                if agent:
                    agent.clear_memory()
                st.rerun()

        # ─── Footer ───────────────────────────────────────────────────────
        st.markdown("""
        <div style="position:absolute; bottom:1rem; left:0; right:0; text-align:center;
                    font-size:0.7rem; color:#4a5568; padding:0 1rem;">
            AI Data Analyst Agent v1.0<br>
            Built with Streamlit + Gemini
        </div>
        """, unsafe_allow_html=True)


def _handle_file_upload(uploaded_file):
    """Validate, load, and profile an uploaded file."""
    loader = DataLoader()
    is_valid, error_msg = loader.validate_file(uploaded_file)

    if not is_valid:
        st.error(error_msg)
        return

    # Reset state if new file
    sm.reset_on_new_file(uploaded_file.name)

    if sm.get("dataset_info") is None:
        with st.spinner("Loading dataset..."):
            dataset_info = loader.load(uploaded_file)
            if dataset_info:
                sm.set("dataset_info", dataset_info)

                # Run profiling immediately
                profiler = DataProfiler()
                profile = profiler.profile(dataset_info.df)
                sm.set("profile_result", profile)

                # Compute KPIs
                kpi_engine = KPIEngine()
                kpi_cards = kpi_engine.compute(dataset_info.df)
                sm.set("kpi_cards", kpi_cards)

                # Auto-generate charts
                auto_viz = AutoViz(dataset_info.df)
                charts = auto_viz.generate()
                sm.set("auto_charts", charts)

                st.success(f"✅ Loaded `{uploaded_file.name}`")
            else:
                st.error(f"Failed to load file. {' | '.join(loader.errors)}")


def _run_ai_analysis(dataset_info):
    """Initialize the Gemini agent and generate insights."""
    api_key = sm.get("api_key")
    if not api_key:
        st.error("Please enter your Gemini API key to use AI features.")
        return

    profile = sm.get("profile_result")

    with st.spinner("🤖 Initializing AI Agent..."):
        try:
            agent = GeminiDataAgent(
                api_key=api_key,
                df=dataset_info.df,
                filename=dataset_info.filename,
            )
            sm.set("agent", agent)
        except Exception as e:
            st.error(f"Failed to initialize Gemini: {str(e)}")
            return

    with st.spinner("💡 Generating business insights..."):
        try:
            insight_engine = InsightEngine(api_key=api_key)
            insights = insight_engine.generate(
                df=dataset_info.df,
                profile=profile,
                filename=dataset_info.filename,
            )
            sm.set("insights", insights)
        except Exception as e:
            st.warning(f"Insight generation failed: {str(e)}")

    sm.set("analysis_done", True)
    st.success("🎉 AI Analysis complete!")
    st.rerun()


def _render_dataset_info(dataset_info):
    """Render compact dataset info cards in sidebar."""
    st.markdown(f"""
    <div style="background:rgba(108,99,255,0.08); border:1px solid rgba(108,99,255,0.2);
                border-radius:10px; padding:0.75rem; font-size:0.82rem;">
        <div style="color:#8C9BB9;">📄 <b style="color:#E0E6F1;">{dataset_info.filename}</b></div>
        <div style="color:#8C9BB9; margin-top:0.3rem;">
            🔢 {dataset_info.num_rows:,} rows × {dataset_info.num_cols} cols
        </div>
        <div style="color:#8C9BB9;">💾 {dataset_info.file_size_mb} MB</div>
    </div>
    """, unsafe_allow_html=True)
