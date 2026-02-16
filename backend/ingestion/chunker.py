"""
Chunker — Semantic text splitting & embedding generation.

Splits extracted PDF text into overlapping chunks, generates embeddings via
OpenAI, and stores everything in ChromaDB + SQLite.
"""

from __future__ import annotations

import uuid
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings

from backend.database import vector_db
from backend.database.relational_db import add_document
from backend.ingestion.document_loader import PageContent

# ── Splitter config ─────────────────────────────────────────────────────────
_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    separators=["\n\n", "\n", ". ", " ", ""],
)

# ── Embeddings model ───────────────────────────────────────────────────────
_embeddings_model = OpenAIEmbeddings(model="text-embedding-3-small")


async def chunk_and_store(
    pages: list[PageContent],
    filename: str,
) -> int:
    """
    Split page texts into chunks, embed them, and persist to ChromaDB + SQLite.

    Args:
        pages: List of PageContent from the document loader.
        filename: Original filename of the uploaded PDF.

    Returns:
        The total number of chunks stored.
    """
    all_chunks: list[str] = []
    all_metadatas: list[dict[str, Any]] = []

    for page in pages:
        chunks = _splitter.split_text(page.text)
        for chunk in chunks:
            all_chunks.append(chunk)
            all_metadatas.append({
                "source": filename,
                "page": page.page_number,
            })

    if not all_chunks:
        return 0

    # Generate embeddings in batch
    embeddings = await _embeddings_model.aembed_documents(all_chunks)

    # Generate unique IDs
    ids = [str(uuid.uuid4()) for _ in all_chunks]

    # Persist to ChromaDB
    vector_db.add_documents(
        ids=ids,
        documents=all_chunks,
        embeddings=embeddings,
        metadatas=all_metadatas,
    )

    # Record in SQLite
    await add_document(filename=filename, chunk_count=len(all_chunks))

    return len(all_chunks)
