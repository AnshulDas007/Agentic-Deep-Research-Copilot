"""
Main — FastAPI application entry point.
"""

from __future__ import annotations

# Patch pydantic v1 for Python 3.14 compatibility (must run before chromadb import)
import backend._compat  # noqa: F401

from contextlib import asynccontextmanager

import os

from backend import settings  # configure paths before storage imports

from fastapi import FastAPI

from backend.api.routes import router
from backend.database.relational_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle hook."""
    # ── Startup ──
    await init_db()
    if os.getenv("DEMO_MODE") == "1":
        from backend.ingestion.demo import verify_corpus
        await verify_corpus()
    yield
    # ── Shutdown ──
    # (nothing to tear down for now)


app = FastAPI(
    title="Agentic Deep-Research Copilot",
    description="AI-powered research assistant with PDF ingestion, vector search, and agentic tool use.",
    version="0.1.0",
    lifespan=lifespan,
)

# ── Register routes ────────────────────────────────────────────────────────
app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": "Agentic Deep-Research Copilot API",
        "demo": os.getenv("DEMO_MODE") == "1",
        "docs": "/docs",
        "status": "running",
    }
