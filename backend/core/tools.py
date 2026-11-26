"""
Tools — LangChain tool definitions for the research agent.

Tools:
  1. search_knowledge_base  — vector similarity search over ingested PDFs
  2. search_semantic_scholar — Semantic Scholar Academic Graph API
  3. web_search              — SerpAPI-powered general web search
"""

from __future__ import annotations

import os
import httpx
from langchain_core.tools import tool

from backend.core.providers import get_embeddings
from backend.database.vector_db import similarity_search


# ── 1. Knowledge-Base Search ───────────────────────────────────────────────

@tool(response_format="content_and_artifact")
async def search_knowledge_base(query: str) -> tuple[str, list[dict]]:
    """
    Search the local knowledge base of uploaded research papers.

    Use this tool to find relevant passages from PDFs the user has uploaded.
    Returns the top-5 most semantically similar text chunks along with their
    source filename and page number.
    """
    embedding = await get_embeddings().aembed_query(query)
    results = similarity_search(query_embedding=embedding, k=5)

    if not results["documents"] or not results["documents"][0]:
        return "No relevant passages found in the knowledge base.", []

    formatted: list[str] = []
    passages = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        source = meta.get("source", "unknown")
        page = meta.get("page", "?")
        if isinstance(page, int) and page > 0:
            passages.append({"filename": source, "page": page, "text": doc})
        formatted.append(
            f"**[{source}, p.{page}]** (similarity: {1 - dist:.2f})\n{doc}"
        )

    return "\n\n---\n\n".join(formatted), passages


# ── 2. Semantic Scholar Search ─────────────────────────────────────────────

@tool
async def search_semantic_scholar(query: str) -> str:
    """
    Search Semantic Scholar for academic papers related to the query.

    Returns titles, authors, citation counts, and abstracts for up to
    5 relevant papers.  Use this to find additional references or
    verify citation metrics.
    """
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {
        "query": query,
        "limit": 5,
        "fields": "title,authors,year,citationCount,abstract,url",
    }
    headers = {}
    api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params=params, headers=headers)
    except httpx.RequestError:
        return "Semantic Scholar is unavailable. Use indexed papers or try again later."

    if resp.status_code != 200:
        return f"Semantic Scholar is unavailable (HTTP {resp.status_code}). Do not retry this turn."

    data = resp.json()
    papers = data.get("data", [])
    if not papers:
        return "No papers found on Semantic Scholar for this query."

    results: list[str] = []
    for p in papers:
        authors = ", ".join(a["name"] for a in (p.get("authors") or [])[:3])
        abstract = (p.get("abstract") or "No abstract available.")[:300]
        results.append(
            f"**{p.get('title', 'Untitled')}** ({p.get('year', 'n/a')})\n"
            f"Authors: {authors}\n"
            f"Citations: {p.get('citationCount', 'n/a')}\n"
            f"URL: {p.get('url', 'n/a')}\n"
            f"Abstract: {abstract}"
        )

    return "\n\n---\n\n".join(results)


# ── 3. Web Search ──────────────────────────────────────────────────────────

@tool
async def web_search(query: str) -> str:
    """
    Perform a general web search using SerpAPI.

    Use this when you need current information, industry standards,
    news, or data not available in academic databases.
    Requires a SERPAPI_API_KEY in the environment.
    """
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        return "Web search unavailable: SERPAPI_API_KEY is not configured."

    url = "https://serpapi.com/search.json"
    params = {
        "q": query,
        "api_key": api_key,
        "num": 5,
    }

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(url, params=params)

    if resp.status_code != 200:
        return f"SerpAPI error (HTTP {resp.status_code}): {resp.text[:300]}"

    data = resp.json()
    organic = data.get("organic_results", [])
    if not organic:
        return "No web results found for this query."

    results: list[str] = []
    for r in organic[:5]:
        results.append(
            f"**{r.get('title', 'No title')}**\n"
            f"URL: {r.get('link', 'n/a')}\n"
            f"Snippet: {r.get('snippet', 'No snippet')}"
        )

    return "\n\n---\n\n".join(results)


# ── All tools list (used by the agent) ─────────────────────────────────────
ALL_TOOLS = [search_knowledge_base, search_semantic_scholar]
if os.getenv("DEMO_MODE") != "1" and os.getenv("SERPAPI_API_KEY"):
    # Only offer web search when a key exists, so the agent never calls a dead tool.
    ALL_TOOLS.append(web_search)
