"""
Streamlit session state manager.
"""

import streamlit as st


def init_session():
    """Initialize all session state keys with defaults."""
    defaults = {
        # Dataset
        "dataset_info": None,
        "profile_result": None,
        "kpi_cards": [],
        "auto_charts": [],
        "insights": None,

        # AI Agent
        "agent": None,
        "codex_agent": None,
        "chat_history": [],  # list of {"role": "user"/"assistant", "content": str}
        "codex_history": [],  # list of codex result dicts
        "api_key": "",
        "openai_api_key": "",

        # UI state
        "active_tab": "dashboard",
        "current_filename": None,
        "analysis_done": False,
        "report_pdf_bytes": None,
        "report_excel_bytes": None,
        "report_powerbi_bytes": None,
    }
    for key, default_val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default_val


def reset_on_new_file(filename: str):
    """Reset analysis state when a new file is uploaded."""
    if st.session_state.get("current_filename") != filename:
        st.session_state.dataset_info = None
        st.session_state.profile_result = None
        st.session_state.kpi_cards = []
        st.session_state.auto_charts = []
        st.session_state.insights = None
        st.session_state.agent = None
        st.session_state.codex_agent = None
        st.session_state.chat_history = []
        st.session_state.codex_history = []
        st.session_state.analysis_done = False
        st.session_state.report_pdf_bytes = None
        st.session_state.report_excel_bytes = None
        st.session_state.report_powerbi_bytes = None
        st.session_state.current_filename = filename


def get(key: str):
    return st.session_state.get(key)


def set(key: str, value):
    st.session_state[key] = value


def append_chat(role: str, content: str):
    st.session_state.chat_history.append({"role": role, "content": content})
