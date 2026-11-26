"""
App — Streamlit main page for the Agentic Deep-Research Copilot.

Layout:
  Sidebar  →  Session list, PDF uploader, documents list
  Main     →  Chat messages area + input box
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure the project root is on sys.path so `frontend` is importable
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import streamlit as st

from frontend import bootstrap

EXAMPLE_QUESTIONS = [
    "What problem does ReAct solve, and how does it differ from chain-of-thought prompting?",
    "How does Self-RAG decide when to retrieve, and what does it add over standard RAG?",
    "Compare Reflexion and Tree of Thoughts: what does each one improve in LLM reasoning?",
]

# ── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Research Copilot",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Start the embedded backend / load settings (no-op for local two-terminal runs)
bootstrap.init()

from frontend import api_client
from frontend.components import (
    render_chat_messages,
    render_documents_list,
    render_file_uploader,
    render_session_sidebar,
)

# ── Premium CSS ─────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    /* ─── Fonts ──────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* ─── Hide Streamlit defaults ────────────────── */
    #MainMenu, footer { visibility: hidden; }
    header[data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: none !important;
    }

    /* ─── Main container ─────────────────────────── */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 900px;
    }

    /* ─── Sidebar ────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0f1a 0%, #1a1a2e 40%, #16213e 100%);
        border-right: 1px solid rgba(102, 126, 234, 0.15);
    }
    section[data-testid="stSidebar"] .stMarkdown { color: #c8cad0; }
    section[data-testid="stSidebar"] .stMarkdown h2 {
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: rgba(200, 202, 208, 0.6);
        margin-bottom: 0.5rem;
        margin-top: 0.5rem;
    }
    section[data-testid="stSidebar"] .stMarkdown hr {
        border-color: rgba(102, 126, 234, 0.12);
        margin: 1rem 0;
    }

    /* Sidebar brand */
    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.6rem 0 1rem 0;
        border-bottom: 1px solid rgba(102, 126, 234, 0.12);
        margin-bottom: 1rem;
    }
    .sidebar-brand-icon {
        font-size: 1.6rem;
        line-height: 1;
    }
    .sidebar-brand-text {
        font-size: 1rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #a78bfa 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.01em;
    }
    .sidebar-brand-tag {
        font-size: 0.6rem;
        color: rgba(167, 139, 250, 0.7);
        font-weight: 500;
        letter-spacing: 0.04em;
    }

    /* Sidebar buttons */
    section[data-testid="stSidebar"] .stButton > button {
        background: rgba(102, 126, 234, 0.08);
        border: 1px solid rgba(102, 126, 234, 0.15);
        color: #c8cad0;
        border-radius: 8px;
        font-size: 0.82rem;
        font-weight: 500;
        padding: 0.4rem 0.75rem;
        transition: all 0.2s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(102, 126, 234, 0.18);
        border-color: rgba(102, 126, 234, 0.35);
        color: #fff;
        transform: translateY(-1px);
    }

    /* New Chat button — primary accent */
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:first-of-type {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(167, 139, 250, 0.2) 100%);
        border: 1px solid rgba(102, 126, 234, 0.3);
    }

    /* ─── Main header ────────────────────────────── */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #a78bfa 50%, #ec4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.2rem;
        font-weight: 800;
        margin-bottom: 0;
        letter-spacing: -0.03em;
        line-height: 1.2;
    }
    .sub-header {
        color: rgba(148, 163, 184, 0.9);
        font-size: 0.95rem;
        font-weight: 400;
        margin-bottom: 1.8rem;
        line-height: 1.5;
    }

    /* ─── Empty / onboarding state ────────────────── */
    .onboarding-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 4rem 2rem;
        margin: 2rem auto;
        max-width: 560px;
    }
    .onboarding-icon {
        font-size: 3.5rem;
        margin-bottom: 1.2rem;
        opacity: 0.85;
    }
    .onboarding-title {
        font-size: 1.3rem;
        font-weight: 700;
        color: #e2e8f0;
        margin-bottom: 0.6rem;
    }
    .onboarding-desc {
        font-size: 0.9rem;
        color: rgba(148,163,184,0.8);
        line-height: 1.6;
        margin-bottom: 1.5rem;
    }
    .onboarding-steps {
        display: grid;
        grid-template-columns: 1fr 1fr 1fr;
        gap: 1rem;
        width: 100%;
        margin-top: 0.5rem;
    }
    .onboarding-step {
        background: rgba(102, 126, 234, 0.06);
        border: 1px solid rgba(102, 126, 234, 0.12);
        border-radius: 12px;
        padding: 1.2rem 0.8rem;
        text-align: center;
        transition: border-color 0.2s ease;
    }
    .onboarding-step:hover {
        border-color: rgba(102, 126, 234, 0.3);
    }
    .onboarding-step-icon { font-size: 1.5rem; margin-bottom: 0.4rem; }
    .onboarding-step-label {
        font-size: 0.75rem;
        font-weight: 600;
        color: #c8cad0;
    }
    .onboarding-step-desc {
        font-size: 0.68rem;
        color: rgba(148,163,184,0.6);
        margin-top: 0.2rem;
        line-height: 1.4;
    }

    /* ─── Chat bubbles ───────────────────────────── */
    .stChatMessage {
        border-radius: 16px !important;
        margin-bottom: 0.6rem;
        padding: 1rem 1.2rem !important;
    }
    div[data-testid="stChatMessage"][data-testid-role="user"] {
        background: rgba(102, 126, 234, 0.06);
        border: 1px solid rgba(102, 126, 234, 0.1);
    }
    div[data-testid="stChatMessage"][data-testid-role="assistant"] {
        background: rgba(30, 30, 46, 0.5);
        border: 1px solid rgba(255,255,255,0.04);
    }

    /* ─── Chat input ─────────────────────────────── */
    .stChatInput > div {
        border-radius: 14px !important;
        border: 1px solid rgba(102, 126, 234, 0.2) !important;
        background: rgba(15, 15, 26, 0.6) !important;
        transition: border-color 0.2s ease;
    }
    .stChatInput > div:focus-within {
        border-color: rgba(102, 126, 234, 0.5) !important;
        box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1) !important;
    }

    /* ─── Status / spinner ───────────────────────── */
    .stSpinner > div { color: #a78bfa !important; }

    /* ─── Document chips in sidebar ──────────────── */
    .doc-chip {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        background: rgba(102, 126, 234, 0.06);
        border: 1px solid rgba(102, 126, 234, 0.1);
        border-radius: 8px;
        padding: 0.45rem 0.7rem;
        margin-bottom: 0.35rem;
        transition: background 0.2s ease;
    }
    .doc-chip:hover { background: rgba(102, 126, 234, 0.12); }
    .doc-chip-icon { font-size: 0.9rem; opacity: 0.7; }
    .doc-chip-name {
        font-size: 0.75rem;
        font-weight: 500;
        color: #c8cad0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        flex: 1;
    }
    .doc-chip-badge {
        font-size: 0.6rem;
        font-weight: 600;
        background: rgba(102, 126, 234, 0.15);
        color: #a78bfa;
        border-radius: 4px;
        padding: 0.1rem 0.35rem;
        white-space: nowrap;
    }

    /* ─── Scrollbar ──────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb {
        background: rgba(102, 126, 234, 0.2);
        border-radius: 3px;
    }
    ::-webkit-scrollbar-thumb:hover { background: rgba(102, 126, 234, 0.35); }

    /* ─── Active session highlight ────────────────── */
    .session-active > button {
        background: rgba(102, 126, 234, 0.2) !important;
        border-color: rgba(102, 126, 234, 0.4) !important;
        color: #fff !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ─────────────────────────────────────────────────────────────────

st.sidebar.markdown(
    """
    <div class="sidebar-brand">
        <span class="sidebar-brand-icon">🔬</span>
        <div>
            <div class="sidebar-brand-text">Research Copilot</div>
            <div class="sidebar-brand-tag">AI-Powered • Agentic</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

active_session = render_session_sidebar()
render_file_uploader()
render_documents_list()




# ── Main Area ───────────────────────────────────────────────────────────────

st.markdown('<p class="main-header">Research Copilot</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Ask about the papers in the knowledge base and check the cited pages.</p>',
    unsafe_allow_html=True,
)

if not active_session:
    st.markdown(
        """
        <div class="onboarding-container">
            <div class="onboarding-icon">🚀</div>
            <div class="onboarding-title">Welcome to Research Copilot</div>
            <div class="onboarding-desc">
                Your AI research partner that reads papers, searches academic databases,
                and synthesizes findings — all through a simple conversation.
            </div>
            <div class="onboarding-steps">
                <div class="onboarding-step">
                    <div class="onboarding-step-icon">💬</div>
                    <div class="onboarding-step-label">New Chat</div>
                    <div class="onboarding-step-desc">Create a session in the sidebar</div>
                </div>
                <div class="onboarding-step">
                    <div class="onboarding-step-icon">📄</div>
                    <div class="onboarding-step-label">Upload PDF</div>
                    <div class="onboarding-step-desc">Add papers to your knowledge base</div>
                </div>
                <div class="onboarding-step">
                    <div class="onboarding-step-icon">🔍</div>
                    <div class="onboarding-step-label">Ask Away</div>
                    <div class="onboarding-step-desc">The agent will research for you</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Load & display conversation history
try:
    messages = api_client.get_messages(active_session)
except Exception:
    st.warning("This chat could not be loaded. Select New Chat or try again when the API is available.")
    st.stop()

if not messages:
    st.markdown(
        """
        <div class="onboarding-container" style="padding: 3rem 2rem;">
            <div class="onboarding-icon">💬</div>
            <div class="onboarding-title">Start the conversation</div>
            <div class="onboarding-desc">
                Ask a research question below. The AI agent will search your knowledge base,
                and academic databases to find answers.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if os.getenv("DEMO_MODE") == "1":
        st.markdown("**Try one of these:**")
        for _q in EXAMPLE_QUESTIONS:
            if st.button(_q, key=f"ex_{_q[:20]}", use_container_width=True):
                st.session_state["pending_prompt"] = _q
                st.rerun()
else:
    render_chat_messages(messages)

# ── Chat Input ──────────────────────────────────────────────────────────────

_DEMO = os.getenv("DEMO_MODE") == "1"
_MAX_CHARS = 500
_MAX_QUESTIONS = int(os.getenv("MAX_QUESTIONS_PER_VISITOR", "5"))

if _DEMO:
    st.caption("Demo chats are temporary. Questions and retrieved passages go to Google Gemini. Academic searches may go to Semantic Scholar. Use public information only.")

prompt = st.chat_input("Ask a research question…")
if not prompt and st.session_state.get("pending_prompt"):
    prompt = st.session_state.pop("pending_prompt")

if prompt and _DEMO:
    if len(prompt) > _MAX_CHARS:
        st.warning(f"Please keep questions under {_MAX_CHARS} characters.")
        st.stop()
    _used = st.session_state.get("question_count", 0)
    if _used >= _MAX_QUESTIONS:
        st.info("You have reached the demo limit for this visit. See the README to run it yourself.")
        st.stop()
    st.session_state["question_count"] = _used + 1

if prompt:
    # Show user message immediately
    with st.chat_message("user", avatar="🧑‍🔬"):
        st.markdown(prompt)

    # Call the agent
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("🔍 Researching — searching papers, databases & web…"):
            try:
                result = api_client.send_message(prompt, active_session)
                answer = result.get("answer", "Sorry, I couldn't generate a response.")
            except Exception as e:
                answer = f"⚠️ Error communicating with backend: {e}"
            st.markdown(answer)
