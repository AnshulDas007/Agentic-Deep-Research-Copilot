"""
Routes — FastAPI REST endpoints.

Endpoints:
  POST   /api/upload              Upload a PDF and ingest it
  POST   /api/chat                Send a message and get an AI response
  POST   /api/sessions            Create a new chat session
  GET    /api/sessions            List all chat sessions
  GET    /api/sessions/{id}/messages   Get messages for a session
  DELETE /api/sessions/{id}       Delete a chat session
  GET    /api/documents           List ingested documents
"""

from __future__ import annotations

import asyncio
import logging
import os
import hashlib
from threading import Lock, BoundedSemaphore
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, Header, HTTPException, UploadFile

from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    MessageInfo,
    SessionCreateRequest,
    SessionInfo,
    UploadResponse,
)
from backend.core.agent import run_agent
from backend.database import relational_db
from backend.ingestion.demo import papers
from backend.ingestion.chunker import chunk_and_store
from backend.ingestion.document_loader import load_pdf

router = APIRouter(prefix="/api")

_UPLOAD_DIR = os.getenv("UPLOAD_DIR", "data/uploads")
_log = logging.getLogger(__name__)

# ── Public-demo settings ────────────────────────────────────────────────────
# DEMO_MODE=1 turns off uploads and the global session list, and hides
# internal error text. DAILY_QUERY_LIMIT caps total chat calls per UTC day so
# a free API quota cannot be used up by one visitor (resets on restart too).
DEMO_MODE = os.getenv("DEMO_MODE", "0") == "1"
_DAILY_LIMIT = int(os.getenv("DAILY_QUERY_LIMIT", "30"))
_VISITOR_LIMIT = int(os.getenv("MAX_QUESTIONS_PER_VISITOR", "5"))
_lock = Lock()
_slots = BoundedSemaphore(2)
_day = None
_counts: dict[str, int] = {}


def _owner(token: str | None) -> str | None:
    if not DEMO_MODE:
        return None
    if not token or not 32 <= len(token) <= 128:
        raise HTTPException(403, "A visitor token is required.")
    return hashlib.sha256(token.encode()).hexdigest()


async def _authorize(session_id: str, token: str | None) -> str | None:
    owner = _owner(token)
    if not await relational_db.can_access(session_id, owner):
        raise HTTPException(404, "Chat session not found.")
    return owner


def _reserve_question(owner: str) -> None:
    global _day
    with _lock:
        today = datetime.now(timezone.utc).date()
        if _day != today:
            _day = today
            _counts.clear()
        if sum(_counts.values()) >= _DAILY_LIMIT:
            raise HTTPException(429, "The demo has reached its daily question limit.")
        if _counts.get(owner, 0) >= _VISITOR_LIMIT:
            raise HTTPException(429, "You have reached the question limit for this visit.")
        _counts[owner] = _counts.get(owner, 0) + 1


def _provider_status(exc: Exception) -> int | None:
    cause = exc
    while cause is not None:
        status = getattr(cause, "code", None) or getattr(cause, "status_code", None)
        if isinstance(status, int):
            return status
        cause = cause.__cause__
    return None


# ── Upload ──────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF, parse it, chunk it, and store embeddings."""
    if DEMO_MODE:
        raise HTTPException(status_code=403, detail="Uploads are disabled in the public demo.")
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    filename = Path(file.filename.replace("\\", "/")).name
    dest = Path(_UPLOAD_DIR) / filename
    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "PDF exceeds the 10 MiB upload limit.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(400, "The file is not a PDF.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with dest.open("xb") as output:
            output.write(content)
    except FileExistsError:
        raise HTTPException(409, "A paper with this filename already exists.")
    try:
        pages = load_pdf(str(dest))
        chunk_count = await chunk_and_store(pages, filename)
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, f"Ingestion failed: {exc}") from exc

    return UploadResponse(
        filename=filename,
        chunk_count=chunk_count,
        message=f"Successfully ingested {chunk_count} chunks from '{filename}'.",
    )


# ── Chat ────────────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, x_visitor_token: str | None = Header(None)):
    """Send a user query to the research agent and return its response."""
    owner = await _authorize(request.session_id, x_visitor_token)
    if DEMO_MODE and len(request.query) > 500:
        raise HTTPException(422, "Please keep demo questions to 500 characters.")
    if DEMO_MODE and not _slots.acquire(blocking=False):
        raise HTTPException(429, "The demo is busy. Try again shortly.")
    try:
        if owner:
            _reserve_question(owner)
        async with asyncio.timeout(120):
            answer = await run_agent(query=request.query, session_id=request.session_id)
    except HTTPException:
        raise
    except TimeoutError as exc:
        raise HTTPException(504, "The research request timed out. Try a narrower question.") from exc
    except Exception as exc:
        status = _provider_status(exc)
        if status == 429:
            raise HTTPException(429, "The model provider has reached its quota. Try again later.") from exc
        _log.error("Agent failed (%s, provider status %s)", type(exc).__name__, status)
        if status and 500 <= status < 600:
            raise HTTPException(503, "The model provider is temporarily unavailable. Try again shortly.") from exc
        detail = "The agent hit an error. Please try again." if DEMO_MODE else f"Agent error: {exc}"
        raise HTTPException(status_code=500, detail=detail) from exc
    finally:
        if DEMO_MODE:
            _slots.release()

    return ChatResponse(answer=answer, session_id=request.session_id)


# ── Sessions ────────────────────────────────────────────────────────────────

@router.post("/sessions", response_model=SessionInfo)
async def create_session(body: SessionCreateRequest, x_visitor_token: str | None = Header(None)):
    """Create a new chat session."""
    session = await relational_db.create_session(title=body.title, owner=_owner(x_visitor_token))
    return SessionInfo(id=session.id, title=session.title, created_at=session.created_at)


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions():
    """List all chat sessions, newest first."""
    if DEMO_MODE:
        return []  # visitors must not see each other's sessions
    sessions = await relational_db.list_sessions()
    return [
        SessionInfo(id=s.id, title=s.title, created_at=s.created_at)
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, x_visitor_token: str | None = Header(None)):
    """Delete a chat session and all its messages."""
    await _authorize(session_id, x_visitor_token)
    await relational_db.delete_session(session_id)
    return {"detail": "Session deleted."}


@router.get("/sessions/{session_id}/messages", response_model=list[MessageInfo])
async def get_messages(session_id: str, x_visitor_token: str | None = Header(None)):
    """Get all messages for a chat session."""
    await _authorize(session_id, x_visitor_token)
    messages = await relational_db.get_messages(session_id, with_evidence=True)
    return [
        MessageInfo(
            id=m.id,
            role=m.role,
            content=m.content,
            timestamp=m.timestamp,
            passages=m.evidence.passages if m.evidence else [],
        )
        for m in messages
    ]


# ── Documents ───────────────────────────────────────────────────────────────

@router.get("/documents")
async def list_documents():
    """List all ingested documents."""
    docs = await relational_db.list_documents()
    identifiers = papers() if DEMO_MODE else {}
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "upload_time": d.upload_time,
            "chunk_count": d.chunk_count,
            "arxiv_id": identifiers.get(d.filename),
        }
        for d in docs
    ]
