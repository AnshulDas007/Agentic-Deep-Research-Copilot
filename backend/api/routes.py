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

import os
import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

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
from backend.ingestion.chunker import chunk_and_store
from backend.ingestion.document_loader import load_pdf

router = APIRouter(prefix="/api")

_UPLOAD_DIR = os.getenv("UPLOAD_DIR", "data/uploads")


# ── Upload ──────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF, parse it, chunk it, and store embeddings."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    # Save to disk
    os.makedirs(_UPLOAD_DIR, exist_ok=True)
    dest = Path(_UPLOAD_DIR) / file.filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        pages = load_pdf(str(dest))
        chunk_count = await chunk_and_store(pages, file.filename)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}")

    return UploadResponse(
        filename=file.filename,
        chunk_count=chunk_count,
        message=f"Successfully ingested {chunk_count} chunks from '{file.filename}'.",
    )


# ── Chat ────────────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a user query to the research agent and return its response."""
    try:
        answer = await run_agent(query=request.query, session_id=request.session_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}")

    return ChatResponse(answer=answer, session_id=request.session_id)


# ── Sessions ────────────────────────────────────────────────────────────────

@router.post("/sessions", response_model=SessionInfo)
async def create_session(body: SessionCreateRequest):
    """Create a new chat session."""
    session = await relational_db.create_session(title=body.title)
    return SessionInfo(id=session.id, title=session.title, created_at=session.created_at)


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions():
    """List all chat sessions, newest first."""
    sessions = await relational_db.list_sessions()
    return [
        SessionInfo(id=s.id, title=s.title, created_at=s.created_at)
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session and all its messages."""
    await relational_db.delete_session(session_id)
    return {"detail": "Session deleted."}


@router.get("/sessions/{session_id}/messages", response_model=list[MessageInfo])
async def get_messages(session_id: str):
    """Get all messages for a chat session."""
    messages = await relational_db.get_messages(session_id)
    return [
        MessageInfo(
            id=m.id,
            role=m.role,
            content=m.content,
            timestamp=m.timestamp,
        )
        for m in messages
    ]


# ── Documents ───────────────────────────────────────────────────────────────

@router.get("/documents")
async def list_documents():
    """List all ingested documents."""
    docs = await relational_db.list_documents()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "upload_time": d.upload_time,
            "chunk_count": d.chunk_count,
        }
        for d in docs
    ]
