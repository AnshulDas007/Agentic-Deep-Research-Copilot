"""
Agent — LangGraph orchestrator & routing logic.

Builds a StateGraph with two nodes:
  • agent  — calls the LLM, which may return tool_calls
  • tools  — executes requested tools

Conditional edge: if the LLM response contains tool calls → route to
the 'tools' node; otherwise → END.
"""

from __future__ import annotations

from typing import Annotated, Sequence, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from backend.core.prompts import SYSTEM_PROMPT
from backend.core.tools import ALL_TOOLS
from backend.database.relational_db import add_message, get_messages


# ── State schema ────────────────────────────────────────────────────────────

def _reducer(existing: Sequence[BaseMessage], new: Sequence[BaseMessage]) -> list[BaseMessage]:
    """Append new messages to existing list."""
    return list(existing) + list(new)


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], _reducer]


# ── LLM ─────────────────────────────────────────────────────────────────────

_llm = ChatOpenAI(model="gpt-4o", temperature=0.2, streaming=True)
_llm_with_tools = _llm.bind_tools(ALL_TOOLS)


# ── Graph nodes ─────────────────────────────────────────────────────────────

async def agent_node(state: AgentState) -> dict:
    """Call the LLM with the current messages."""
    response = await _llm_with_tools.ainvoke(state["messages"])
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
    db_messages = await get_messages(session_id)
    history: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in db_messages:
        if m.role == "user":
            history.append(HumanMessage(content=m.content))
        elif m.role == "assistant":
            history.append(AIMessage(content=m.content))

    # Append new user message
    history.append(HumanMessage(content=query))

    # Run the graph
    result = await _compiled_graph.ainvoke({"messages": history})

    # Extract final assistant reply
    final_messages = result["messages"]
    assistant_reply = ""
    for msg in reversed(final_messages):
        if isinstance(msg, AIMessage) and not msg.tool_calls:
            assistant_reply = msg.content
            break

    # Persist to database
    await add_message(session_id, "user", query)
    await add_message(session_id, "assistant", assistant_reply)

    return assistant_reply
