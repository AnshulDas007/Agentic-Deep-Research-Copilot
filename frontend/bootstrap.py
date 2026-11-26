"""Start one private FastAPI server for a Streamlit Community Cloud instance."""
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
log = logging.getLogger(__name__)


def _health(url: str) -> bool:
    try:
        response = requests.get(url, timeout=1)
        body = response.json()
        return (response.ok and body.get("service") == "Agentic Deep-Research Copilot API"
                and body.get("demo") is (os.getenv("DEMO_MODE") == "1"))
    except (requests.RequestException, ValueError, AttributeError):
        return False


@st.cache_resource(show_spinner=False)
def _start(port: int, demo: bool):
    import uvicorn

    url = f"http://127.0.0.1:{port}"
    if demo:
        subprocess.run([sys.executable, "scripts/ingest_demo.py"], cwd=ROOT,
                       check=True, timeout=300)
    server = uvicorn.Server(uvicorn.Config("backend.main:app", host="127.0.0.1",
                                           port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(90):
        if server.started and _health(url):
            return thread
        if not thread.is_alive():
            break
        time.sleep(1)
    server.should_exit = True
    raise RuntimeError("Backend startup failed")


def init() -> None:
    load_dotenv(ROOT / ".env")
    if st.secrets.load_if_toml_exists():
        for key, value in st.secrets.items():
            if isinstance(value, (str, int, float)):
                os.environ.setdefault(key, str(value))
    if os.getenv("EMBEDDED_BACKEND") != "1":
        return
    port = int(os.getenv("BACKEND_PORT", "8000"))
    url = f"http://127.0.0.1:{port}"
    os.environ["BACKEND_URL"] = url
    try:
        with st.spinner("Preparing the paper index and starting the research API…"):
            thread = _start(port, os.getenv("DEMO_MODE") == "1")
            if not thread.is_alive() or not _health(url):
                raise RuntimeError("Backend stopped responding")
    except Exception:
        log.exception("Embedded startup failed")
        st.error("The paper index or API is unavailable. Check the app logs and restart the app.")
        st.stop()
