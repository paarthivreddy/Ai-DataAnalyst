"""
Codex Code Lab UI — OpenAI Codex code generation and execution interface.
"""

import streamlit as st
import pandas as pd
import core.session_manager as sm
from ai.codex_agent import CodexAgent


def render_codex_lab():
    """Render the full Codex Code Lab tab UI."""

    dataset_info = sm.get("dataset_info")
    openai_key = sm.get("openai_api_key") or ""

    # ── Header ──────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:1.5rem;">
        <div style="display:flex; align-items:center; gap:0.8rem; margin-bottom:0.3rem;">
            <div style="font-size:2rem;">⚡</div>
            <h2 style="background:linear-gradient(135deg,#FF6B9D,#FFB347,#6C63FF);
                       -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                       background-clip:text; margin:0; font-size:1.8rem;">
                Codex Code Lab
            </h2>
        </div>
        <p style="color:#8C9BB9; margin:0; font-size:0.9rem;">
            Powered by OpenAI GPT-4o · Write natural language → Get executable Python code + live results
        </p>
    </div>
    """, unsafe_allow_html=True)

    if not dataset_info:
        _render_empty("📂", "No Dataset Loaded", "Upload a CSV or Excel file first.")
        return

    # ── OpenAI Key Check ────────────────────────────────────────────────────
    if not openai_key:
        st.markdown("""
        <div style="background:rgba(255,107,157,0.08); border:1px solid rgba(255,107,157,0.3);
                    border-radius:12px; padding:1rem 1.2rem; margin-bottom:1.5rem;">
            <div style="font-size:1rem; font-weight:600; color:#FF6B9D; margin-bottom:0.3rem;">
                🔑 OpenAI API Key Required
            </div>
            <div style="color:#8C9BB9; font-size:0.85rem;">
                Enter your OpenAI API key in the sidebar to use Codex features.
                Get yours at <a href="https://platform.openai.com/api-keys" target="_blank"
                style="color:#FFB347;">platform.openai.com</a>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Feature Badges ───────────────────────────────────────────────────────
    st.markdown("""
    <div style="display:flex; gap:0.5rem; flex-wrap:wrap; margin-bottom:1.5rem;">
        <span style="background:rgba(108,99,255,0.15); color:#6C63FF; border:1px solid rgba(108,99,255,0.3);
                     padding:0.25rem 0.8rem; border-radius:100px; font-size:0.78rem; font-weight:600;">
            🐍 Pandas Code Gen
        </span>
        <span style="background:rgba(0,212,170,0.12); color:#00D4AA; border:1px solid rgba(0,212,170,0.25);
                     padding:0.25rem 0.8rem; border-radius:100px; font-size:0.78rem; font-weight:600;">
            ▶ Live Execution
        </span>
        <span style="background:rgba(255,107,157,0.12); color:#FF6B9D; border:1px solid rgba(255,107,157,0.25);
                     padding:0.25rem 0.8rem; border-radius:100px; font-size:0.78rem; font-weight:600;">
            📈 Auto Plotly Charts
        </span>
        <span style="background:rgba(255,179,71,0.12); color:#FFB347; border:1px solid rgba(255,179,71,0.25);
                     padding:0.25rem 0.8rem; border-radius:100px; font-size:0.78rem; font-weight:600;">
            🔧 Auto Error Fix
        </span>
        <span style="background:rgba(108,99,255,0.12); color:#6C63FF; border:1px solid rgba(108,99,255,0.25);
                     padding:0.25rem 0.8rem; border-radius:100px; font-size:0.78rem; font-weight:600;">
            💬 Plain English Explain
        </span>
    </div>
    """, unsafe_allow_html=True)

    # ── Suggested Queries ────────────────────────────────────────────────────
    cols_list = dataset_info.column_names
    num_col = next((c for c in cols_list if any(k in c.lower() for k in ["revenue","sales","price","amount","total","count"])), cols_list[0] if cols_list else "value")
    cat_col = next((c for c in cols_list if dataset_info.df[c].dtype == object), cols_list[-1] if cols_list else "category")

    suggestions = [
        f"Show top 10 {cat_col} by total {num_col}",
        f"Plot distribution of {num_col} as a histogram",
        f"Find rows where {num_col} is above the 90th percentile",
        f"Calculate correlation matrix for all numeric columns",
        f"Group by {cat_col} and compute mean, std, min, max of {num_col}",
        f"Show missing values per column as a bar chart",
        f"Filter rows where {num_col} > average {num_col}",
        f"Create a scatter plot of the top 2 numeric columns",
    ]

    st.markdown("**💡 Try a query:**")
    sug_cols = st.columns(4)
    for i, sug in enumerate(suggestions[:8]):
        with sug_cols[i % 4]:
            if st.button(f"→ {sug[:38]}...", key=f"codex_sug_{i}", use_container_width=True,
                         help=sug):
                st.session_state["codex_query_prefill"] = sug

    # ── Query Input Form ─────────────────────────────────────────────────────
    st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)

    prefill = st.session_state.pop("codex_query_prefill", "")

    with st.form("codex_form", clear_on_submit=True):
        col_input, col_btn = st.columns([5, 1])
        with col_input:
            query = st.text_input(
                "Natural language query",
                value=prefill,
                placeholder="e.g. Show top 10 categories by revenue and plot as bar chart",
                label_visibility="collapsed",
                key="codex_input",
            )
        with col_btn:
            run = st.form_submit_button("⚡ Run", use_container_width=True, type="primary")

    if run and query.strip():
        if not openai_key:
            st.error("🔑 Please enter your OpenAI API key in the sidebar first.")
        else:
            _execute_codex_query(query.strip(), dataset_info, openai_key)

    # ── Previous Results ─────────────────────────────────────────────────────
    codex_history = sm.get("codex_history") or []
    if codex_history:
        st.markdown("<hr style='border-color:rgba(255,255,255,0.07); margin:1.5rem 0;'>", unsafe_allow_html=True)
        st.markdown("### 🕓 Previous Results")
        for entry in reversed(codex_history[-5:]):
            _render_codex_result(entry)


def _execute_codex_query(query: str, dataset_info, openai_key: str):
    """Initialize Codex agent and run the query."""
    with st.spinner("⚡ Generating & executing code..."):
        try:
            # Reuse or create agent
            agent = sm.get("codex_agent")
            if agent is None:
                agent = CodexAgent(
                    api_key=openai_key,
                    df=dataset_info.df,
                    filename=dataset_info.filename,
                )
                sm.set("codex_agent", agent)

            result_dict = agent.generate_and_run(query)
            result_dict["query"] = query

            # Append to history
            history = sm.get("codex_history") or []
            history.append(result_dict)
            sm.set("codex_history", history[-10:])  # Keep last 10

        except Exception as e:
            st.error(f"Codex agent error: {str(e)}")
            return

    st.rerun()


def _render_codex_result(entry: dict):
    """Render a single Codex result card."""
    query = entry.get("query", "")
    code = entry.get("code", "")
    result = entry.get("result")
    result_type = entry.get("result_type", "text")
    explanation = entry.get("explanation", "")
    error = entry.get("error")

    with st.expander(f"⚡ `{query[:80]}`", expanded=True):
        # Explanation
        if explanation:
            st.markdown(f"""
            <div style="background:rgba(108,99,255,0.08); border-left:3px solid #6C63FF;
                        border-radius:0 8px 8px 0; padding:0.7rem 1rem; margin-bottom:1rem;
                        color:#E0E6F1; font-size:0.88rem; line-height:1.6;">
                💬 {explanation}
            </div>
            """, unsafe_allow_html=True)

        # Code display
        if code:
            with st.expander("🐍 View Generated Code", expanded=False):
                st.code(code, language="python")
                col1, col2 = st.columns([3, 1])
                with col2:
                    st.download_button(
                        "⬇ Download .py",
                        data=code,
                        file_name=f"codex_analysis.py",
                        mime="text/x-python",
                        use_container_width=True,
                    )

        # Error display
        if error:
            st.markdown(f"""
            <div style="background:rgba(255,107,107,0.1); border:1px solid rgba(255,107,107,0.3);
                        border-radius:8px; padding:0.8rem; font-size:0.8rem; color:#FF6B6B;">
                ⚠️ <strong>Execution Error:</strong><br>
                <code style="color:#FFB347;">{error[:300]}</code>
            </div>
            """, unsafe_allow_html=True)

        # Result display
        if result is not None and result_type != "error":
            st.markdown("**📊 Result:**")
            if result_type == "figure":
                import plotly.graph_objects as go
                if isinstance(result, go.Figure):
                    st.plotly_chart(result, use_container_width=True)

            elif result_type == "dataframe":
                if isinstance(result, pd.DataFrame):
                    st.dataframe(result, use_container_width=True, height=min(400, 35 * (len(result) + 2)))
                    st.caption(f"{len(result):,} rows × {len(result.columns)} columns")
                    csv_bytes = result.to_csv(index=False).encode()
                    st.download_button(
                        "⬇ Download as CSV",
                        data=csv_bytes,
                        file_name="codex_result.csv",
                        mime="text/csv",
                        use_container_width=False,
                    )

            elif result_type == "number":
                st.markdown(f"""
                <div style="background:rgba(0,212,170,0.1); border:1px solid rgba(0,212,170,0.3);
                            border-radius:10px; padding:1rem 1.5rem; display:inline-block;">
                    <div style="font-size:2rem; font-weight:800; color:#00D4AA;">
                        {result:,.4g}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            elif result_type == "text":
                st.markdown(f"""
                <div style="background:rgba(26,31,50,0.8); border:1px solid rgba(255,255,255,0.08);
                            border-radius:10px; padding:1rem; color:#E0E6F1; font-size:0.9rem;">
                    {str(result)}
                </div>
                """, unsafe_allow_html=True)


def _render_empty(icon, title, msg):
    st.markdown(f"""
    <div style="text-align:center; padding:4rem 2rem; background:rgba(255,107,157,0.05);
                border:1px dashed rgba(255,107,157,0.3); border-radius:16px; margin-top:2rem;">
        <div style="font-size:3rem;">{icon}</div>
        <h3 style="color:#FF6B9D; margin:1rem 0 0.5rem;">{title}</h3>
        <p style="color:#4a5568;">{msg}</p>
    </div>
    """, unsafe_allow_html=True)
