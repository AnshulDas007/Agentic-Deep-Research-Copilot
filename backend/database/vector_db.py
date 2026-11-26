"""
Vector Database — ChromaDB wrapper for embedding storage & similarity search.
"""

from __future__ import annotations

import os
from typing import Any
from functools import lru_cache

import chromadb

# ── Configuration ───────────────────────────────────────────────────────────
_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "data/chroma_db")
_COLLECTION_NAME = "research_documents"

# Ensure the persistence directory exists
os.makedirs(_PERSIST_DIR, exist_ok=True)

_client: chromadb.ClientAPI | None = None


def _get_client() -> chromadb.ClientAPI:
    """Lazy-init the ChromaDB persistent client."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=_PERSIST_DIR)
    return _client


@lru_cache(maxsize=4)
def get_or_create_collection(name: str = _COLLECTION_NAME) -> chromadb.Collection:
    """Return (or create) a ChromaDB collection."""
    provider = os.getenv("EMBEDDING_PROVIDER", "local")
    model = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5") if provider == "local" else "text-embedding-3-small"
    signature = f"{provider}/{model}"
    collection = _get_client().get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine", "embedding_model": signature},
    )
    if (collection.metadata or {}).get("embedding_model") != signature:
        raise ValueError("Embedding model mismatch. Choose fresh paired SQLite and Chroma paths and re-index.")
    return collection


def add_documents(
    ids: list[str],
    documents: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict[str, Any]] | None = None,
    collection_name: str = _COLLECTION_NAME,
) -> None:
    """Insert chunks with pre-computed embeddings into ChromaDB."""
    collection = get_or_create_collection(collection_name)
    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas or [{} for _ in ids],
    )


def similarity_search(
    query_embedding: list[float],
    k: int = 5,
    collection_name: str = _COLLECTION_NAME,
    where: dict | None = None,
) -> dict[str, Any]:
    """
    Return the top-k most similar documents.

    Returns the raw ChromaDB query result dict with keys:
      ids, documents, metadatas, distances
    """
    collection = get_or_create_collection(collection_name)
    kwargs: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": k,
    }
    if where:
        kwargs["where"] = where
    return collection.query(**kwargs)


def count_documents(collection_name: str = _COLLECTION_NAME) -> int:
    """Return the total number of chunks stored."""
    collection = get_or_create_collection(collection_name)
    return collection.count()
