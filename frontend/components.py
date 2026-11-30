"""Notebook navigation, paper library and per-answer evidence."""
import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from frontend import api_client

ASSETS = Path(__file__).with_name("assets")
FEATURED = {
    "ReAct.pdf": ("ReAct", "Yao et al.", "How does ReAct use reasoning and actions together?"),
    "Self_RAG.pdf": ("Self-RAG", "Asai et al.", "How does Self-RAG decide when to retrieve evidence?"),
    "Tree_of_Thoughts.pdf": ("Tree of Thoughts", "Yao et al.", "How does Tree of Thoughts explore different reasoning paths?"),
}


def open_upload():
    st.session_state.workspace = "Library"
    st.session_state.open_uploader = True


def draft_question(filename):
    st.session_state.workspace = "Notebook"
    st.session_state.paper_draft = f"What are the main findings in {filename}? Cite the PDF pages."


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
                if st.button(question, key=f"paper_{name}", icon=":material/arrow_forward:",
                             disabled=disabled, width="stretch"):
                    choice = question
    return choice


def library(documents, demo):
    with st.container(key="library_intro"):
        st.title("Paper library")
        st.write(f"{len(documents)} papers · {sum(d['chunk_count'] for d in documents):,} indexed passages")
    if "indexed_notice" in st.session_state:
        st.success(st.session_state.pop("indexed_notice"))
    if not demo:
        show_upload = st.session_state.get("open_uploader", False) or not documents
        with st.expander("Add a PDF", expanded=show_upload, icon=":material/upload_file:"):
            upload = st.file_uploader("Select a text-based PDF", type=["pdf"], max_upload_size=10, help="Choose a PDF with selectable text.")
            if upload and st.button("Index paper"):
                with st.spinner("Indexing paper…"):
                    result = api_client.upload_pdf(upload.getvalue(), upload.name)
                st.session_state.pop("open_uploader", None)
                st.session_state.indexed_notice = f"Paper added to the library · {result['chunk_count']} passages indexed."
                st.rerun()
    if not documents:
        return
    search = st.text_input("Filter papers", placeholder="Find a paper by filename", icon=":material/search:")
    found = [d for d in documents if search.casefold() in d["filename"].replace("_", " ").casefold()
             or search.casefold() in d["filename"].casefold()]
    if not found:
        st.info("No papers match that filename.")
    for doc in sorted(found, key=lambda d: d["filename"].casefold()):
        name = doc["filename"]
        with st.container(border=True, key=f"library_row_{doc['id']}"):
            st.html(f'<div class="paper-filename">{escape(name)}</div>')
            st.caption(f"{doc['chunk_count']} indexed passages")
            with st.container(horizontal=True, gap="small"):
                st.button("Ask about paper", key=f"draft_{doc['id']}", icon=":material/chat:",
                          on_click=draft_question, args=(name,))
                if doc.get("arxiv_id"):
                    st.link_button("Open PDF", f"https://arxiv.org/pdf/{doc['arxiv_id']}",
                                   icon=":material/open_in_new:")


def render_message(message, paper_ids):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        passages = message.get("passages", [])
        if not passages:
            return
        with st.expander(f"Retrieved passages ({len(passages)})", icon=":material/menu_book:"):
            rows = []
            for i, source in enumerate(passages, start=1):
                name, page = source["filename"], source["page"]
                link = ""
                if name in paper_ids:
                    url = f"https://arxiv.org/pdf/{paper_ids[name]}#page={page}"
                    link = f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">Read PDF page {page}</a>'
                rows.append(
                    f'<details class="source-excerpt" name="passages-{message["id"]}"'
                    f'{" open" if i == 1 else ""}><summary>{i}. {escape(name)} · p. {page}</summary>'
                    f'<blockquote>{escape(source["text"])}</blockquote>{link}</details>'
                )
            st.html("".join(rows))
