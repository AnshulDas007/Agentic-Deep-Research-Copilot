import asyncio
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.api import routes
from backend.core import providers
from backend.database import relational_db, vector_db
from backend.ingestion.demo import indexed_counts, verify_corpus

A = {"X-Visitor-Token": "a" * 40}
B = {"X-Visitor-Token": "b" * 40}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(routes, "DEMO_MODE", True)
    monkeypatch.setattr(routes, "_counts", {})
    with TestClient(app) as client:
        yield client


def new_chat(api, token=A):
    result = api.post("/api/sessions", headers=token, json={})
    assert result.status_code == 200
    return result.json()["id"]


def ask(api, sid, token=A, query="What is ReAct?"):
    return api.post("/api/chat", headers=token, json={"query": query, "session_id": sid})


def test_demo_access(api, monkeypatch):
    sid = new_chat(api)
    other = new_chat(api, B)
    run = AsyncMock(return_value="reply")
    monkeypatch.setattr(routes, "run_agent", run)
    assert api.post("/api/sessions", json={}).status_code == 403
    assert api.get("/api/sessions").json() == []
    assert api.post("/api/upload", files={"file": ("paper.pdf", b"sample")}).status_code == 403
    path = f"/api/sessions/{sid}"
    assert api.get(path + "/messages", headers=B).status_code == 404
    assert api.delete(path, headers=B).status_code == 404
    assert ask(api, sid, B).status_code == 404
    assert ask(api, other, A).status_code == 404
    assert ask(api, "unknown").status_code == 404
    assert ask(api, sid, query="x" * 501).status_code == 422
    run.assert_not_awaited()
    assert ask(api, sid).status_code == 200
    asyncio.run(relational_db.save_turn(sid, "question", "answer"))
    assert len(api.get(path + "/messages", headers=A).json()) == 2
    assert api.delete(path, headers=A).status_code == 200
    assert api.get(path + "/messages", headers=A).status_code == 404
    assert asyncio.run(relational_db.get_messages(sid)) == []


def test_quotas(api, monkeypatch):
    monkeypatch.setattr(routes, "_DAILY_LIMIT", 2)
    monkeypatch.setattr(routes, "_VISITOR_LIMIT", 1)
    monkeypatch.setattr(routes, "run_agent", AsyncMock(return_value="answer"))
    assert ask(api, new_chat(api)).status_code == 200
    assert "visit" in ask(api, new_chat(api)).json()["detail"]
    assert ask(api, new_chat(api, B), B).status_code == 200
    assert "daily" in ask(api, new_chat(api)).json()["detail"]


def test_provider_quota_and_private_error(api, monkeypatch):
    from google.genai.errors import ClientError

    provider_error = ClientError(429, {"error": {"message": "provider details"}})
    run = AsyncMock(side_effect=provider_error)
    monkeypatch.setattr(routes, "run_agent", run)
    sid = new_chat(api)
    response = ask(api, sid)
    assert response.status_code == 429
    assert "quota" in response.json()["detail"]
    run.assert_awaited_once()
    run.side_effect = RuntimeError("private details")
    response = ask(api, sid)
    assert response.status_code == 500
    assert "private details" not in response.text


def test_provider_guards(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.delenv("LLM_MODEL")
    with pytest.raises(ValueError, match="LLM_MODEL"):
        providers.get_llm()
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    with pytest.raises(ValueError, match="Demo mode"):
        providers.get_llm()
    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    with pytest.raises(ValueError, match="local"):
        providers.get_embeddings()


def test_missing_or_partial_corpus(monkeypatch):
    asyncio.run(relational_db.init_db())
    with pytest.raises(ValueError, match="missing papers"):
        asyncio.run(verify_corpus())
    doc = type("Doc", (), {"filename": "ReAct.pdf", "chunk_count": 4})()
    monkeypatch.setattr(relational_db, "list_documents", AsyncMock(return_value=[doc]))
    with pytest.raises(ValueError, match="Inconsistent index"):
        asyncio.run(indexed_counts())


def test_change_embedding_model_requires_new_index(monkeypatch):
    vector_db.get_or_create_collection("model_test")
    vector_db.get_or_create_collection.cache_clear()
    monkeypatch.setenv("EMBEDDING_MODEL", "different-model")
    with pytest.raises(ValueError, match="model mismatch"):
        vector_db.get_or_create_collection("model_test")


def test_temporarily_unavailable_provider(api, monkeypatch):
    from google.genai.errors import ServerError

    error = ServerError(503, {"error": {"message": "internal details"}})
    monkeypatch.setattr(routes, "run_agent", AsyncMock(side_effect=error))
    response = ask(api, new_chat(api))
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]
    assert "internal details" not in response.text


def test_agent_uses_tool_and_bounded_history(api, monkeypatch):
    from langchain_core.messages import AIMessage, ToolMessage
    from backend.core import agent, tools

    sid = new_chat(api)
    for i in range(5):
        asyncio.run(relational_db.save_turn(sid, f"Question {i}", f"Answer {i}"))
    search = {"documents": [["passage"]], "metadatas": [[{"source": "paper.pdf", "page": 1}]],
              "distances": [[0.1]]}
    monkeypatch.setattr(tools, "get_embeddings", lambda: AsyncMock())
    monkeypatch.setattr(tools, "similarity_search", lambda **kwargs: search)
    model = AsyncMock()
    model.ainvoke.side_effect = [
        AIMessage(content="", tool_calls=[{"id": "search-call", "name": "search_knowledge_base",
                                            "args": {"query": "topic"}}]),
        AIMessage(content="A supported answer [paper.pdf, p.1]."),
    ]
    monkeypatch.setattr(agent, "_llm_with_tools", model)
    response = ask(api, sid)
    assert response.status_code == 200
    first, second = [call.args[0] for call in model.ainvoke.await_args_list]
    assert len(first) == 8  # system prompt, six recent messages, current question
    assert first[1].content == "Question 2"
    assert isinstance(second[-1], ToolMessage)
    assert "paper.pdf, p.1" in second[-1].content
    path = f"/api/sessions/{sid}/messages"
    saved = api.get(path, headers=A).json()
    assert saved[-1]["content"] == response.json()["answer"]
    assert saved[-1]["passages"] == [{"filename": "paper.pdf", "page": 1, "text": "passage"}]
    assert saved[0]["passages"] == []
    assert api.get(path, headers=B).status_code == 404
    assert api.delete(f"/api/sessions/{sid}", headers=A).status_code == 200
    async def deleted_evidence():
        async with relational_db.async_session_factory() as db:
            return await db.get(relational_db.MessageEvidence, saved[-1]["id"])
    assert asyncio.run(deleted_evidence()) is None


def test_demo_rejects_unexpected_documents(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    doc = type("Doc", (), {"filename": "personal.pdf", "chunk_count": 1})()
    monkeypatch.setattr(relational_db, "list_documents", AsyncMock(return_value=[doc]))
    with pytest.raises(ValueError, match="Unexpected documents"):
        asyncio.run(indexed_counts())


def test_agent_finishes_after_two_tool_rounds(monkeypatch):
    from langchain_core.messages import AIMessage
    from backend.core import agent

    requests = [AIMessage(content="", tool_calls=[{"name": "search_knowledge_base",
                "args": {"query": "research"}, "id": str(i)}]) for i in range(2)]
    model = AsyncMock()
    model.ainvoke.return_value = AIMessage(content="Evidence is insufficient.")
    monkeypatch.setattr(agent, "_llm", model)
    result = asyncio.run(agent.agent_node({"messages": requests}))
    assert result["messages"][0].content == "Evidence is insufficient."
    model.ainvoke.assert_awaited_once()
