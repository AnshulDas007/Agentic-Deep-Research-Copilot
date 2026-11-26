"""
Schemas — Pydantic request / response models for the REST API.
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


# ── Chat ────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="The user's question or message.")
    session_id: str = Field(..., description="ID of the chat session.")


class ChatResponse(BaseModel):
    answer: str
    session_id: str


# ── Upload ──────────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    filename: str
    chunk_count: int
    message: str


# ── Sessions & Messages ────────────────────────────────────────────────────

class SessionInfo(BaseModel):
    id: str
    title: str
    created_at: datetime


class Passage(BaseModel):
    filename: str
    page: int
    text: str


class MessageInfo(BaseModel):
    id: int
    role: str
    content: str
    timestamp: datetime
    passages: list[Passage] = Field(default_factory=list)


class SessionCreateRequest(BaseModel):
    title: str = "New Chat"
