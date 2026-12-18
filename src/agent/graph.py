"""LangGraph StateGraph wiring the self-correcting Coder + Tester loop."""

from __future__ import annotations

import time
from typing import Literal

from langgraph.graph import END, StateGraph

from src.agent.nodes import coder_node, retrieve_context_node, tester_node
from src.agent.state import AgentState
from src.config import settings


def _should_retry(state: AgentState) -> Literal["coder", "done"]:
    """Route back to Coder if tests failed and retries remain."""
    if state.get("test_passed"):
        return "done"
    if state.get("attempt", 0) >= state.get("max_retries", settings.max_retries):
        return "done"
    return "coder"


def build_agent_graph():
    """Compile the LangGraph self-correcting codebase workflow."""
    graph = StateGraph(AgentState)
    graph.add_node("retriever", retrieve_context_node)
    graph.add_node("coder", coder_node)
    graph.add_node("tester", tester_node)

    graph.set_entry_point("retriever")
    graph.add_edge("retriever", "coder")
    graph.add_edge("coder", "tester")
    graph.add_conditional_edges(
        "tester",
        _should_retry,
        {
            "coder": "coder",
            "done": END,
        },
    )
    return graph.compile()


def run_self_correcting_fix(
    repo_dir: str,
    issue_description: str,
    test_target: str = "",
    max_retries: int | None = None,
    task_id: str = "task-1",
) -> AgentState:
    """Execute the end-to-end self-correcting fix loop and measure latency."""
    app = build_agent_graph()
    start = time.perf_counter()
    result = app.invoke(
        {
            "task_id": task_id,
            "repo_dir": repo_dir,
            "issue_description": issue_description,
            "test_target": test_target,
            "attempt": 0,
            "max_retries": max_retries or settings.max_retries,
            "history": [],
        }
    )
    result["latency_ms"] = round((time.perf_counter() - start) * 1000, 2)
    return result
