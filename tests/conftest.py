"""Use disposable storage and a dummy credential even if the checkout has a .env."""
import os
from tempfile import TemporaryDirectory
from pathlib import Path

_data = TemporaryDirectory()
root = Path(_data.name)
os.environ.update(
    SQLITE_DB_PATH=str(root / "app.db"),
    CHROMA_PERSIST_DIR=str(root / "chroma"),
    UPLOAD_DIR=str(root / "uploads"),
    EMBEDDING_CACHE_DIR=str(root / "models"),
    DEMO_MODE="0",
    LLM_PROVIDER="gemini",
    GOOGLE_API_KEY="offline-test",
    LLM_MODEL="offline-test-model",
    EMBEDDING_PROVIDER="local",
    EMBEDDING_MODEL="BAAI/bge-small-en-v1.5",
)
