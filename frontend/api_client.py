"""
API Client — Thin HTTP wrapper for communicating with the FastAPI backend.
"""

from __future__ import annotations

import os
import secrets

import streamlit as st
from typing import Any

import requests

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
_API = f"{BACKEND_URL}/api"


def _headers() -> dict[str, str]:
    if os.getenv("DEMO_MODE") != "1":
        return {}
    if "visitor_token" not in st.session_state:
        st.session_state.visitor_token = secrets.token_urlsafe(32)
    return {"X-Visitor-Token": st.session_state.visitor_token}


def _handle(resp: requests.Response) -> Any:
    """Raise on HTTP error, return parsed JSON."""
    if not resp.ok:
        detail = resp.json().get("detail", "The request failed.")
        raise RuntimeError(detail if isinstance(detail, str) else "Invalid request.")
    return resp.json()


# ── Upload ──────────────────────────────────────────────────────────────────

def upload_pdf(file_bytes: bytes, filename: str) -> dict:
    """Upload a PDF to the backend for ingestion."""
    resp = requests.post(
        f"{_API}/upload",
        files={"file": (filename, file_bytes, "application/pdf")},
        headers=_headers(), timeout=240,
    )
    return _handle(resp)


# ── Chat ────────────────────────────────────────────────────────────────────

def send_message(query: str, session_id: str) -> dict:
    """Send a chat message and return the agent's answer."""
    resp = requests.post(
        f"{_API}/chat",
        json={"query": query, "session_id": session_id},
        headers=_headers(), timeout=240,
    )
    return _handle(resp)


# ── Sessions ────────────────────────────────────────────────────────────────

def create_session(title: str = "New Chat") -> dict:
    """Create a new chat session."""
    resp = requests.post(f"{_API}/sessions", json={"title": title}, headers=_headers(), timeout=10)
    return _handle(resp)


def get_sessions() -> list[dict]:
    """List all chat sessions."""
    resp = requests.get(f"{_API}/sessions", headers=_headers(), timeout=10)
    return _handle(resp)


def get_messages(session_id: str) -> list[dict]:
    """Get messages for a session."""
    resp = requests.get(f"{_API}/sessions/{session_id}/messages", headers=_headers(), timeout=10)
    return _handle(resp)


def delete_session(session_id: str) -> None:
    """Delete a chat session."""
    _handle(requests.delete(f"{_API}/sessions/{session_id}", headers=_headers(), timeout=10))


# ── Documents ───────────────────────────────────────────────────────────────

def get_documents() -> list[dict]:
    """List all ingested documents."""
    resp = requests.get(f"{_API}/documents", headers=_headers(), timeout=10)
    return _handle(resp)
