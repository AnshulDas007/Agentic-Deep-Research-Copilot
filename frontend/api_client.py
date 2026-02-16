"""
API Client — Thin HTTP wrapper for communicating with the FastAPI backend.
"""

from __future__ import annotations

import os
from typing import Any

import requests

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
_API = f"{BACKEND_URL}/api"


def _handle(resp: requests.Response) -> Any:
    """Raise on HTTP error, return parsed JSON."""
    resp.raise_for_status()
    return resp.json()


# ── Upload ──────────────────────────────────────────────────────────────────

def upload_pdf(file_bytes: bytes, filename: str) -> dict:
    """Upload a PDF to the backend for ingestion."""
    resp = requests.post(
        f"{_API}/upload",
        files={"file": (filename, file_bytes, "application/pdf")},
        timeout=120,
    )
    return _handle(resp)


# ── Chat ────────────────────────────────────────────────────────────────────

def send_message(query: str, session_id: str) -> dict:
    """Send a chat message and return the agent's answer."""
    resp = requests.post(
        f"{_API}/chat",
        json={"query": query, "session_id": session_id},
        timeout=120,
    )
    return _handle(resp)


# ── Sessions ────────────────────────────────────────────────────────────────

def create_session(title: str = "New Chat") -> dict:
    """Create a new chat session."""
    resp = requests.post(f"{_API}/sessions", json={"title": title}, timeout=10)
    return _handle(resp)


def get_sessions() -> list[dict]:
    """List all chat sessions."""
    resp = requests.get(f"{_API}/sessions", timeout=10)
    return _handle(resp)


def get_messages(session_id: str) -> list[dict]:
    """Get messages for a session."""
    resp = requests.get(f"{_API}/sessions/{session_id}/messages", timeout=10)
    return _handle(resp)


def delete_session(session_id: str) -> None:
    """Delete a chat session."""
    requests.delete(f"{_API}/sessions/{session_id}", timeout=10)


# ── Documents ───────────────────────────────────────────────────────────────

def get_documents() -> list[dict]:
    """List all ingested documents."""
    resp = requests.get(f"{_API}/documents", timeout=10)
    return _handle(resp)
