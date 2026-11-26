"""Configure chat and embedding clients for local and demo modes."""
from __future__ import annotations

import asyncio
import os
from functools import lru_cache


# ── Chat model ──────────────────────────────────────────────────────────────

def get_llm():
    """Return a LangChain chat model that supports tool calling."""
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    model = os.getenv("LLM_MODEL")
    if os.getenv("DEMO_MODE") == "1":
        if provider != "gemini" or os.getenv("EMBEDDING_PROVIDER", "local") != "local":
            raise ValueError("Demo mode requires Gemini and local embeddings.")
    if not model:
        raise ValueError("Set LLM_MODEL to a tool-capable model available to your account.")
    temperature = float(os.getenv("LLM_TEMPERATURE", "0.2"))
    options = {
        "model": model,
        "temperature": temperature,
        "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "1024")),
        "max_retries": 1,
        "timeout": 45,
    }
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        # Gemini Flash-Lite models use their own sampling defaults.
        options.pop("temperature")
        return ChatGoogleGenerativeAI(vertexai=False, **options)
    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(**options)
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(**options)

    raise ValueError(f"Unknown LLM_PROVIDER: {provider!r}")


# ── Embeddings ──────────────────────────────────────────────────────────────

class LocalEmbeddings:
    """Small on-CPU embedding model (fastembed / ONNX). No API key, no cost."""

    def __init__(self, model_name: str | None = None, cache_dir: str | None = None):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(
            model_name=model_name or "BAAI/bge-small-en-v1.5",
            cache_dir=cache_dir,
            threads=2,
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        return [vec.tolist() for vec in self._model.embed(texts)]

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        # The model is CPU-bound, so keep it off the event loop.
        return await asyncio.to_thread(self._embed, list(texts))

    async def aembed_query(self, text: str) -> list[float]:
        return (await self.aembed_documents([text]))[0]


@lru_cache(maxsize=1)
def get_embeddings():
    """Return an object with aembed_documents() and aembed_query()."""
    provider = os.getenv("EMBEDDING_PROVIDER", "local").lower()

    if os.getenv("DEMO_MODE") == "1" and provider != "local":
        raise ValueError("Demo mode requires local embeddings.")
    if provider == "local":
        return LocalEmbeddings(
            model_name=os.getenv("EMBEDDING_MODEL"),
            cache_dir=os.getenv("EMBEDDING_CACHE_DIR"),
        )

    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model="text-embedding-3-small")

    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider!r}")
