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

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, delete, event, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship, selectinload

# ── Configuration ───────────────────────────────────────────────────────────
_DB_PATH = os.getenv("SQLITE_DB_PATH", "data/app.db")
_DB_URL = f"sqlite+aiosqlite:///{_DB_PATH}"

engine = create_async_engine(_DB_URL, echo=False)
# SQLite requires enabling foreign keys on every connection.
@event.listens_for(engine.sync_engine, "connect")
def _enable_foreign_keys(connection, _record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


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


class SessionOwner(Base):
    __tablename__ = "session_owners"

    session_id = Column(String, ForeignKey("chat_sessions.id"), primary_key=True)
    token_hash = Column(String, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)  # "user" | "assistant" | "tool"
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=_utcnow)

    session = relationship("ChatSession", back_populates="messages")


    evidence = relationship("MessageEvidence", uselist=False)


class MessageEvidence(Base):
    """Optional retrieval snapshot. Earlier messages have no matching row."""
    __tablename__ = "message_evidence"

    message_id = Column(Integer, ForeignKey("chat_messages.id", ondelete="CASCADE"), primary_key=True)
    passages = Column(JSON, nullable=False)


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

async def create_session(title: str = "New Chat", owner: str | None = None) -> ChatSession:
    async with async_session_factory() as session:
        chat = ChatSession(id=_uuid(), title=title)
        session.add(chat)
        if owner:
            await session.flush()
            session.add(SessionOwner(session_id=chat.id, token_hash=owner))
        await session.commit()
        await session.refresh(chat)
        return chat


async def list_sessions() -> list[ChatSession]:
    async with async_session_factory() as session:
        result = await session.execute(
            select(ChatSession).order_by(ChatSession.created_at.desc())
        )
        return list(result.scalars().all())


async def can_access(session_id: str, owner: str | None) -> bool:
    async with async_session_factory() as session:
        if owner is None:
            return await session.get(ChatSession, session_id) is not None
        saved = await session.get(SessionOwner, session_id)
        return saved is not None and saved.token_hash == owner


async def delete_session(session_id: str) -> None:
    async with async_session_factory() as session:
        await session.execute(delete(ChatMessage).where(ChatMessage.session_id == session_id))
        await session.execute(delete(SessionOwner).where(SessionOwner.session_id == session_id))
        await session.execute(
            delete(ChatSession).where(ChatSession.id == session_id)
        )
        await session.commit()


async def save_turn(session_id: str, question: str, answer: str, passages: list | None = None) -> None:
    async with async_session_factory() as session:
        reply = ChatMessage(session_id=session_id, role="assistant", content=answer)
        if passages:
            reply.evidence = MessageEvidence(passages=passages)
        session.add_all([ChatMessage(session_id=session_id, role="user", content=question), reply])
        title = " ".join(question.split())[:64]
        await session.execute(update(ChatSession).where(
            ChatSession.id == session_id, ChatSession.title == "New Chat"
        ).values(title=title or "New Chat"))
        await session.commit()


async def get_messages(session_id: str, limit: int | None = None, *, with_evidence=False) -> list[ChatMessage]:
    async with async_session_factory() as session:
        query = select(ChatMessage).where(ChatMessage.session_id == session_id)
        if with_evidence:
            query = query.options(selectinload(ChatMessage.evidence))
        result = await session.scalars(query.order_by(ChatMessage.id.desc()).limit(limit))
        return list(reversed(result.all()))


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
