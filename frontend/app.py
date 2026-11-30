"""Streamlit research notebook."""
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from frontend import bootstrap

st.set_page_config(page_title="Research Copilot", page_icon=":material/menu_book:", layout="wide")
bootstrap.init()

from frontend import api_client
from frontend.components import create_chat, library, open_upload, render_message, sidebar, starter_cards

st.html(Path(__file__).with_name("notebook.css"))
demo = os.getenv("DEMO_MODE") == "1"
try:
    active = sidebar(demo)
    documents = api_client.get_documents()
except Exception:
    st.error("The research API is unavailable. Check that the server is running and refresh.")
    st.stop()

st.session_state.setdefault("workspace", "Notebook")
view = st.segmented_control("Workspace", ["Notebook", "Library"], key="workspace",
                            required=True, label_visibility="collapsed")
if view == "Library":
    try:
        library(documents, demo)
    except Exception as error:
        st.error(f"Could not index the paper. {error}")
    st.stop()

try:
    messages = api_client.get_messages(active) if active else []
except Exception:
    st.error("This conversation could not be loaded. Try again or start a new conversation.")
    st.stop()

with st.container(key="notebook_intro"):
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.title("Research notebook")
        if not demo:
            st.button("Add a PDF", icon=":material/upload_file:", on_click=open_upload)
    if not messages:
        st.write("Ask a question across your papers. Open the retrieved passages to check the answer.")
        if not documents and not demo:
            st.caption("Add your first PDF to search its pages.")

paper_ids = {d["filename"]: d["arxiv_id"] for d in documents if d.get("arxiv_id")}
for message in messages:
    render_message(message, paper_ids)

limit = int(os.getenv("MAX_QUESTIONS_PER_VISITOR", "5"))
used = st.session_state.get("question_count", 0)
locked = demo and used >= limit
if demo:
    st.caption(f"{max(0, limit - used)} of {limit} demo questions remaining this visit.")

if "paper_draft" in st.session_state:
    st.session_state.question_composer = st.session_state.pop("paper_draft")

# Keeping the first question near the notebook heading also works on small screens.
def composer():
    return st.chat_input("Ask about your papers…", key="question_composer", max_chars=500 if demo else 2000, disabled=locked)

if messages:
    prompt = composer()
else:
    with st.container():
        prompt = composer()
    if demo:
        starter = starter_cards(documents, locked)
        prompt = prompt or starter

if locked:
    st.info("The question limit for this visit has been reached. You can still read your chats and browse the library.")
elif prompt and prompt.strip():
    try:
        if not active:
            active = create_chat()
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.spinner("Reading sources and preparing an answer…"):
            if demo:
                st.session_state.question_count = used + 1
            api_client.send_message(prompt, active)
        if demo and not messages:
            st.session_state.my_sessions[active] = " ".join(prompt.split())[:64]
        st.rerun()
    except Exception as error:
        st.error(f"Could not complete the question. {error}")
