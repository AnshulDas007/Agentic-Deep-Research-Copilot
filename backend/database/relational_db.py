"""
Relational Database — SQLAlchemy async models & helpers for SQLite.

Tables:
  - ChatSession: groups related messages together
  - ChatMessage: individual user / assistant / tool messages
  - Document:    metadata for each uploaded & ingested PDF
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship

# ── Configuration ───────────────────────────────────────────────────────────
_DB_PATH = os.getenv("SQLITE_DB_PATH", "data/app.db")
_DB_URL = f"sqlite+aiosqlite:///{_DB_PATH}"

engine = create_async_engine(_DB_URL, echo=False)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# ── Base ────────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Models ──────────────────────────────────────────────────────────────────

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True, default=_uuid)
    title = Column(String, default="New Chat")
    created_at = Column(DateTime, default=_utcnow)

    messages = relationship(
        "ChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.timestamp",
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)  # "user" | "assistant" | "tool"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=_utcnow)

    session = relationship("ChatSession", back_populates="messages")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=_uuid)
    filename = Column(String, nullable=False)
    upload_time = Column(DateTime, default=_utcnow)
    chunk_count = Column(Integer, default=0)


# ── Lifecycle ───────────────────────────────────────────────────────────────

async def init_db() -> None:
    """Create all tables (idempotent)."""
    os.makedirs(os.path.dirname(_DB_PATH) or ".", exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ── CRUD helpers ────────────────────────────────────────────────────────────

async def create_session(title: str = "New Chat") -> ChatSession:
    async with async_session_factory() as session:
        chat = ChatSession(id=_uuid(), title=title)
        session.add(chat)
        await session.commit()
        await session.refresh(chat)
        return chat


async def list_sessions() -> list[ChatSession]:
    async with async_session_factory() as session:
        result = await session.execute(
            select(ChatSession).order_by(ChatSession.created_at.desc())
        )
        return list(result.scalars().all())


async def delete_session(session_id: str) -> None:
    async with async_session_factory() as session:
        await session.execute(
            delete(ChatSession).where(ChatSession.id == session_id)
        )
        await session.commit()


async def add_message(session_id: str, role: str, content: str) -> ChatMessage:
    async with async_session_factory() as session:
        msg = ChatMessage(session_id=session_id, role=role, content=content)
        session.add(msg)
        await session.commit()
        await session.refresh(msg)
        return msg


async def get_messages(session_id: str) -> list[ChatMessage]:
    async with async_session_factory() as session:
        result = await session.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.timestamp)
        )
        return list(result.scalars().all())


async def add_document(filename: str, chunk_count: int) -> Document:
    async with async_session_factory() as session:
        doc = Document(id=_uuid(), filename=filename, chunk_count=chunk_count)
        session.add(doc)
        await session.commit()
        await session.refresh(doc)
        return doc


async def list_documents() -> list[Document]:
    async with async_session_factory() as session:
        result = await session.execute(
            select(Document).order_by(Document.upload_time.desc())
        )
        return list(result.scalars().all())
