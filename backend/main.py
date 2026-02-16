"""
Main — FastAPI application entry point.
"""

from __future__ import annotations

# Patch pydantic v1 for Python 3.14 compatibility (must run before chromadb import)
import backend._compat  # noqa: F401

from contextlib import asynccontextmanager

from dotenv import load_dotenv

# Load .env BEFORE any other imports that read env vars
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.database.relational_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle hook."""
    # ── Startup ──
    await init_db()
    yield
    # ── Shutdown ──
    # (nothing to tear down for now)


app = FastAPI(
    title="Agentic Deep-Research Copilot",
    description="AI-powered research assistant with PDF ingestion, vector search, and agentic tool use.",
    version="0.1.0",
    lifespan=lifespan,
)

# ── CORS (allow Streamlit frontend) ────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routes ────────────────────────────────────────────────────────
app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": "Agentic Deep-Research Copilot API",
        "docs": "/docs",
        "status": "running",
    }
