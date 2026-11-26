"""Notebook navigation, paper library and per-answer evidence."""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

from frontend import api_client

ASSETS = Path(__file__).with_name("assets")
FEATURED = {
    "ReAct.pdf": ("ReAct", "Yao et al.", "How does ReAct use reasoning and actions together?"),
    "Self_RAG.pdf": ("Self-RAG", "Asai et al.", "How does Self-RAG decide when to retrieve evidence?"),
    "Tree_of_Thoughts.pdf": ("Tree of Thoughts", "Yao et al.", "How does Tree of Thoughts explore different reasoning paths?"),
}


def create_chat():
    session = api_client.create_session()
    st.session_state.setdefault("my_sessions", {})[session["id"]] = session["title"]
    st.session_state.active_session = session["id"]
    return session["id"]


def sidebar(demo):
    with st.sidebar:
        st.html('<div class="notebook-brand"><span class="notebook-mark" aria-hidden="true"></span>Research Copilot</div>')
        if st.button("New conversation", icon=":material/add:", type="primary", width="stretch"):
            create_chat()
            st.session_state.workspace = "Notebook"
        st.divider()
        st.markdown("**Conversations**")
        if demo:
            mine = st.session_state.setdefault("my_sessions", {})
            if not mine:
                create_chat()
            sessions = list(reversed(mine.items()))
        else:
            sessions = [(s["id"], s["title"]) for s in api_client.get_sessions()]
        active = st.session_state.get("active_session")
        if sessions and active not in dict(sessions):
            active = st.session_state.active_session = sessions[0][0]
        if not sessions:
            active = None
            st.caption("Your conversations will appear here.")
        for sid, title in sessions:
            label = "Untitled conversation" if title == "New Chat" else title
            if st.button(label, key=f"session_{sid}", width="stretch",
                         type="secondary" if sid == active else "tertiary"):
                active = st.session_state.active_session = sid
                st.session_state.workspace = "Notebook"
        if active:
            with st.popover("Manage conversation", icon=":material/more_horiz:"):
                if st.button("Delete this conversation", icon=":material/delete:"):
                    api_client.delete_session(active)
                    st.session_state.get("my_sessions", {}).pop(active, None)
                    st.session_state.active_session = None
                    st.rerun()
        if demo:
            st.divider()
            st.caption("Temporary chats · Read-only library")
            with st.expander("Demo limits & privacy"):
                st.write("Questions and retrieved passages go to Gemini. Academic searches may go to Semantic Scholar. Use public information only.")
        return active


@lru_cache(maxsize=3)
def cover_data(filename):
    image = (ASSETS / Path(filename).with_suffix(".webp")).read_bytes()
    return base64.b64encode(image).decode("ascii")


def starter_cards(documents, disabled):
    available = {d["filename"] for d in documents}
    featured = [name for name in FEATURED if name in available]
    if not featured:
        return None
    st.subheader("Start with a paper")
    choice = None
    with st.container(key="paper_cards"):
        for i, (name, column) in enumerate(zip(featured, st.columns(len(featured)))):
            title, author, question = FEATURED[name]
            with column.container(border=True):
                st.html(f'<div class="paper-cover cover-{i}"><img alt="" src="data:image/webp;base64,{cover_data(name)}"></div>')
                st.subheader(title)
                st.caption(author)
                if st.button("Ask about this paper", key=f"paper_{name}", help=question, icon=":material/arrow_forward:",
                             disabled=disabled, width="stretch"):
                    choice = question
    return choice


def library(documents, demo):
    with st.container(key="library_intro"):
        st.title("Paper library")
        st.write(f"{len(documents)} papers · {sum(d['chunk_count'] for d in documents):,} indexed passages")
    if not demo:
        with st.expander("Add a PDF", expanded=not documents):
            upload = st.file_uploader("Select a text-based PDF", type=["pdf"], help="Maximum 10 MiB.")
            if upload and st.button("Index paper"):
                with st.spinner("Indexing paper…"):
                    api_client.upload_pdf(upload.getvalue(), upload.name)
                st.rerun()
    if not documents:
        st.info("The library is empty.")
        return
    search = st.text_input("Filter papers", placeholder="Find a paper by filename", icon=":material/search:")
    found = [d for d in documents if search.casefold() in d["filename"].replace("_", " ").casefold()
             or search.casefold() in d["filename"].casefold()]
    if not found:
        st.info("No papers match that filename.")
    for doc in sorted(found, key=lambda d: d["filename"].casefold()):
        with st.container(border=True):
            st.text(doc["filename"])
            st.caption(f"{doc['chunk_count']} indexed passages")
            if doc.get("arxiv_id"):
                st.link_button("Open paper", f"https://arxiv.org/pdf/{doc['arxiv_id']}", icon=":material/open_in_new:")


def render_message(message, paper_ids):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        passages = message.get("passages", [])
        if passages:
            with st.expander(f"Retrieved passages ({len(passages)})", icon=":material/menu_book:"):
                for i, passage in enumerate(passages):
                    name, page = passage["filename"], passage["page"]
                    if i:
                        st.divider()
                    st.text(f"{name} · p. {page}")
                    st.text(passage["text"])
                    if name in paper_ids:
                        st.link_button(f"Read PDF page {page}", f"https://arxiv.org/pdf/{paper_ids[name]}#page={page}")
