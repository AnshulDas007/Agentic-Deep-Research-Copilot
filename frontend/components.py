"""
Components — Reusable Streamlit UI widgets.
"""

from __future__ import annotations

import os
from html import escape

import streamlit as st
from frontend import api_client


def _demo() -> bool:
    return os.getenv("DEMO_MODE") == "1"


# ── Sidebar: Session List ───────────────────────────────────────────────────

def render_session_sidebar() -> str | None:
    """
    Render session list in the sidebar.
    Returns the currently selected session_id (or None).
    """
    st.sidebar.markdown("## 💬 sessions")

    if st.sidebar.button(
        "➕  New Chat",
        use_container_width=True,
        help="Start a new conversation",
    ):
        try:
            session = api_client.create_session()
        except Exception:
            st.sidebar.error("Could not create a chat. Check the API and try again.")
            return None
        st.session_state["active_session"] = session["id"]
        st.session_state.setdefault("my_sessions", {})[session["id"]] = session.get("title", "New Chat")
        st.rerun()

    try:
        if _demo():
            # Public demo: show only the chats started in THIS browser session.
            mine = st.session_state.setdefault("my_sessions", {})
            if not mine:
                first = api_client.create_session()
                mine[first["id"]] = first.get("title", "New Chat")
                st.session_state["active_session"] = first["id"]
            sessions = [{"id": sid, "title": title} for sid, title in mine.items()]
        else:
            sessions = api_client.get_sessions()
    except Exception:
        st.sidebar.warning("⚠️ Cannot reach backend.")
        return None

    if not sessions:
        st.sidebar.caption("No sessions yet — click **New Chat** above.")
        return None

    active = st.session_state.get("active_session")

    for s in sessions:
        sid = s["id"]
        is_active = sid == active
        col1, col2 = st.sidebar.columns([5, 1])
        with col1:
            label = s.get("title", "Untitled")[:28]
            if col1.button(
                f"{'▸ ' if is_active else '  '}{label}",
                key=f"sel_{sid}",
                use_container_width=True,
                help="Open this chat session",
            ):
                st.session_state["active_session"] = sid
                st.rerun()
        with col2:
            if col2.button(
                "🗑️",
                key=f"del_{sid}",
                help="Delete this chat and all its messages",
            ):
                try:
                    api_client.delete_session(sid)
                except Exception:
                    st.sidebar.error("Could not delete this chat. Try again.")
                    return active
                st.session_state.get("my_sessions", {}).pop(sid, None)
                if active == sid:
                    st.session_state["active_session"] = None
                st.rerun()

    return active


# ── Sidebar: File Uploader ─────────────────────────────────────────────────

def render_file_uploader() -> None:
    """Render a PDF upload widget in the sidebar."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 📁 upload papers")

    if _demo():
        st.sidebar.caption("Uploads are turned off in the public demo. The papers below are pre-loaded.")
        return

    uploaded = st.sidebar.file_uploader(
        "Choose a PDF",
        type=["pdf"],
        accept_multiple_files=False,
        label_visibility="collapsed",
        help="Upload an academic paper (PDF) to add it to your knowledge base",
    )

    if uploaded is not None:
        if st.sidebar.button(
            "⬆️  Process & Index PDF",
            use_container_width=True,
            help="Extract text, split into chunks, generate embeddings, and index for AI search",
        ):
            with st.sidebar.status(
                "Processing PDF — extracting text, generating embeddings…",
                expanded=True,
            ) as status:
                try:
                    result = api_client.upload_pdf(uploaded.read(), uploaded.name)
                    status.update(label="✅ Indexed successfully!", state="complete")
                    st.sidebar.success(result.get("message", "Upload complete."))
                except Exception as e:
                    status.update(label="❌ Processing failed", state="error")
                    st.sidebar.error(f"Upload failed: {e}")


# ── Sidebar: Uploaded Documents ─────────────────────────────────────────────

def render_documents_list() -> None:
    """Show a list of indexed documents in the sidebar as styled chips."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 📚 knowledge base")
    try:
        docs = api_client.get_documents()
    except Exception:
        docs = []

    if not docs:
        st.sidebar.caption("No documents indexed yet — upload a PDF above.")
        return

    for d in docs:
        fname = escape(d.get("filename", "unknown.pdf"))
        chunks = d.get("chunk_count", 0)
        st.sidebar.markdown(
            f"""
            <div class="doc-chip">
                <span class="doc-chip-icon">📄</span>
                <span class="doc-chip-name" title="{fname}">{fname}</span>
                <span class="doc-chip-badge">{chunks} chunks</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ── Chat Messages ───────────────────────────────────────────────────────────

def render_chat_messages(messages: list[dict]) -> None:
    """Render a list of chat messages in the main area."""
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        avatar = "🧑‍🔬" if role == "user" else "🤖"
        with st.chat_message(role, avatar=avatar):
            st.markdown(content)
