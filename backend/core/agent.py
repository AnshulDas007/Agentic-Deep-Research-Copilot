"""
Agent — LangGraph orchestrator & routing logic.

Builds a StateGraph with two nodes:
  • agent  — calls the LLM, which may return tool_calls
  • tools  — executes requested tools

Conditional edge: if the LLM response contains tool calls → route to
the 'tools' node; otherwise → END.
"""

from __future__ import annotations

import logging
import os
from typing import Annotated, Sequence, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from backend.core.prompts import SYSTEM_PROMPT
from backend.core.providers import get_llm
from backend.core.tools import ALL_TOOLS
from backend.database.relational_db import save_turn, get_messages


# ── State schema ────────────────────────────────────────────────────────────

def _reducer(existing: Sequence[BaseMessage], new: Sequence[BaseMessage]) -> list[BaseMessage]:
    """Append new messages to existing list."""
    return list(existing) + list(new)


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], _reducer]


# ── LLM ─────────────────────────────────────────────────────────────────────

_llm = get_llm()
_llm_with_tools = _llm.bind_tools(ALL_TOOLS)


# Upper bound on graph steps per question (each agent turn and each tool turn
# counts as one step). Keeps one question from looping and burning free quota.
_MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "8"))
_log = logging.getLogger(__name__)


def _as_text(content) -> str:
    """Some providers return a list of content blocks instead of a string."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


# ── Graph nodes ─────────────────────────────────────────────────────────────

async def agent_node(state: AgentState) -> dict:
    """Call the LLM with the current messages."""
    messages = state["messages"]
    # Persisted history contains only final answers, so tool requests belong to this turn.
    rounds = sum(1 for msg in messages if isinstance(msg, AIMessage) and msg.tool_calls)
    model = _llm if rounds >= 2 else _llm_with_tools
    response = await model.ainvoke(messages)
    return {"messages": [response]}


tool_node = ToolNode(ALL_TOOLS)


# ── Routing ─────────────────────────────────────────────────────────────────

def should_continue(state: AgentState) -> str:
    """Decide whether to call tools or finish."""
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    return END


# ── Build the graph ─────────────────────────────────────────────────────────

def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    graph.set_entry_point("agent")

    graph.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", END: END},
    )
    graph.add_edge("tools", "agent")  # after tool execution, go back to agent

    return graph


_compiled_graph = _build_graph().compile()


# ── Public API ──────────────────────────────────────────────────────────────

async def run_agent(query: str, session_id: str) -> str:
    """
    Run the research agent for a single user query.

    1. Load conversation history from the database.
    2. Append the new user query.
    3. Invoke the LangGraph agent.
    4. Persist the user and assistant messages.
    5. Return the final assistant response text.
    """
    # Load history
    db_messages = await get_messages(session_id, limit=6)
    history: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in db_messages:
        if m.role == "user":
            history.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            history.append(AIMessage(content=m.content))

    # Append new user message
    history.append(HumanMessage(content=query))

    # Run the graph (bounded)
    assistant_reply = ""
    try:
        result = await _compiled_graph.ainvoke(
            {"messages": history},
            config={"recursion_limit": _MAX_STEPS},
        )
    except GraphRecursionError:
        _log.warning("Agent hit the step limit (%s) for session %s", _MAX_STEPS, session_id)
        result = None
        assistant_reply = (
            "I reached my step limit before finishing this question. "
            "Try a narrower question, or ask about one paper at a time."
        )

    # Extract final assistant reply
    passages = {}
    if result is not None:
        turn = result["messages"][len(history):]
        for msg in turn:
            if isinstance(msg, ToolMessage) and msg.name == "search_knowledge_base":
                for passage in msg.artifact or []:
                    key = (passage["filename"], passage["page"], passage["text"])
                    passages[key] = passage
        for msg in reversed(turn):
            if isinstance(msg, AIMessage) and not msg.tool_calls:
                assistant_reply = _as_text(msg.content)
                break

    if not assistant_reply.strip():
        raise ValueError("Model returned an empty answer.")

    # Persist to database
    await save_turn(session_id, query, assistant_reply, list(passages.values()))

    return assistant_reply
