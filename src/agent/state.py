"""LangGraph shared state for the Coder + Tester self-correction loop."""

from __future__ import annotations

from typing import Any, Dict, List, TypedDict


class AgentState(TypedDict, total=False):
    task_id: str
    repo_dir: str
    issue_description: str
    test_target: str
    retrieved_chunks: List[Dict[str, Any]]
    target_file: str
    proposed_patch: str
    test_passed: bool
    test_feedback: str
    attempt: int
    max_retries: int
    latency_ms: float
    history: List[Dict[str, Any]]
