"""Shared settings for the API, ingestion command and Streamlit launcher."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def configure_paths() -> None:
    demo = os.getenv("DEMO_MODE") == "1"
    base = ROOT / "data" / ("demo" if demo else "local_v2")
    for name, path in {
        "SQLITE_DB_PATH": base / "app.db",
        "CHROMA_PERSIST_DIR": base / "chroma",
        "UPLOAD_DIR": base / "uploads",
        "DEMO_DOCS_DIR": base / "papers",
        "EMBEDDING_CACHE_DIR": ROOT / "data" / "models",
    }.items():
        os.environ.setdefault(name, str(path))


configure_paths()
