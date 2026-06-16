"""
AI Chat interface UI component.
"""

import streamlit as st
import core.session_manager as sm
from visualizations.auto_viz import AutoViz


def render_chat_interface():
    """Render the full AI chat interface with message history."""

    dataset_info = sm.get("dataset_info")
    agent = sm.get("agent")
    chat_history = sm.get("chat_history") or []

    # ─── Header ─────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:1.5rem;">
        <h2 style="background:linear-gradient(135deg,#6C63FF,#00D4AA);
                   -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                   background-clip:text; margin:0; font-size:1.8rem;">
            💬 AI Data Chat
        </h2>
        <p style="color:#8C9BB9; margin:0.3rem 0 0; font-size:0.9rem;">
            Ask anything about your data in natural language
        </p>
    </div>
    """, unsafe_allow_html=True)

    if not dataset_info:
        _render_empty_state()
        return

    if not agent:
        _render_no_agent_state()
        return

    # ─── Suggested Prompts ───────────────────────────────────────────────────
    if not chat_history:
        _render_suggested_prompts(dataset_info)

    # ─── Chat History ────────────────────────────────────────────────────────
    chat_container = st.container()
    with chat_container:
        for msg in chat_history:
            _render_message(msg["role"], msg["content"])

    # ─── Input Box ───────────────────────────────────────────────────────────
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    with st.form(key="chat_form", clear_on_submit=True):
        col1, col2 = st.columns([5, 1])
        with col1:
            user_input = st.text_input(
                "Message",
                placeholder="e.g. 'What are the top performing categories by revenue?'",
                label_visibility="collapsed",
                key="chat_input",
            )
        with col2:
            submitted = st.form_submit_button("Send ▶", use_container_width=True, type="primary")

    if submitted and user_input.strip():
        _handle_message(user_input.strip(), agent, dataset_info)


def _handle_message(user_input: str, agent, dataset_info):
    """Process user message, get AI response, and update chat."""
    sm.append_chat("user", user_input)

    with st.spinner("🤖 Analyzing..."):
        # Get AI text response
        response = agent.analyze_query(user_input)
        sm.append_chat("assistant", response)

        # Try to generate a chart if query implies visualization
        viz_keywords = ["show", "chart", "plot", "visualize", "graph", "distribution", "compare", "trend", "relationship"]
        if any(kw in user_input.lower() for kw in viz_keywords):
            suggestion = agent.suggest_chart(user_input)
            if suggestion:
                auto_viz = AutoViz(dataset_info.df)
                fig = auto_viz.chart_from_ai_suggestion(suggestion)
                if fig:
                    # Store chart to render after rerun
                    charts = sm.get("auto_charts") or []
                    # Add at front
                    from visualizations.auto_viz import AutoChart
                    charts.insert(0, AutoChart(
                        figure=fig,
                        title=suggestion.get("title", "Chart"),
                        chart_type=suggestion.get("chart_type", "chart"),
                        description=suggestion.get("reasoning", ""),
                    ))
                    sm.set("auto_charts", charts[:8])

    st.rerun()


def _render_message(role: str, content: str):
    """Render a single chat message bubble."""
    if role == "user":
        st.markdown(f"""
        <div style="display:flex; justify-content:flex-end; margin:0.6rem 0;">
            <div style="background:linear-gradient(135deg,#6C63FF,#5a52e0);
                        color:white; border-radius:18px 18px 4px 18px;
                        padding:0.7rem 1rem; max-width:70%; font-size:0.9rem;
                        box-shadow:0 4px 15px rgba(108,99,255,0.3);">
                {content}
            </div>
            <div style="margin-left:0.5rem; font-size:1.2rem; align-self:flex-end;">👤</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # AI response: render markdown properly
        st.markdown(f"""
        <div style="display:flex; align-items:flex-start; margin:0.6rem 0;">
            <div style="font-size:1.5rem; margin-right:0.5rem; flex-shrink:0;">🤖</div>
            <div style="background:rgba(26,31,50,0.8);
                        border:1px solid rgba(108,99,255,0.2);
                        color:#E0E6F1; border-radius:4px 18px 18px 18px;
                        padding:0.8rem 1rem; max-width:80%; font-size:0.88rem;
                        line-height:1.6; backdrop-filter:blur(10px);">
                {content}
            </div>
        </div>
        """, unsafe_allow_html=True)


def _render_suggested_prompts(dataset_info):
    """Render clickable suggested prompts when chat is empty."""
    cols = dataset_info.column_names
    prompts = [
        f"Give me a complete summary of this dataset",
        f"What are the key trends and patterns in the data?",
        f"Are there any anomalies or outliers I should know about?",
        f"What columns are most strongly correlated?",
        f"What business insights can you extract from this data?",
        f"Show me a distribution analysis of {cols[0] if cols else 'the data'}",
    ]

    st.markdown("""
    <div style="margin-bottom:1rem;">
        <p style="color:#8C9BB9; font-size:0.85rem; margin-bottom:0.5rem;">✨ Suggested questions:</p>
    </div>
    """, unsafe_allow_html=True)

    cols_ui = st.columns(2)
    for i, prompt in enumerate(prompts[:6]):
        with cols_ui[i % 2]:
            if st.button(f"💬 {prompt}", key=f"prompt_{i}", use_container_width=True):
                agent = sm.get("agent")
                if agent:
                    _handle_message(prompt, agent, dataset_info)


def _render_empty_state():
    st.markdown("""
    <div style="text-align:center; padding:4rem 2rem; background:rgba(108,99,255,0.05);
                border:1px dashed rgba(108,99,255,0.3); border-radius:16px;">
        <div style="font-size:3rem;">📂</div>
        <h3 style="color:#8C9BB9; margin:1rem 0 0.5rem;">No Dataset Loaded</h3>
        <p style="color:#4a5568;">Upload a CSV or XLSX file using the sidebar to get started.</p>
    </div>
    """, unsafe_allow_html=True)


def _render_no_agent_state():
    st.markdown("""
    <div style="text-align:center; padding:4rem 2rem; background:rgba(255,179,71,0.05);
                border:1px dashed rgba(255,179,71,0.3); border-radius:16px;">
        <div style="font-size:3rem;">🔑</div>
        <h3 style="color:#FFB347; margin:1rem 0 0.5rem;">AI Agent Not Initialized</h3>
        <p style="color:#8C9BB9;">Enter your Gemini API key in the sidebar and click <b>Run AI Analysis</b>.</p>
    </div>
    """, unsafe_allow_html=True)
