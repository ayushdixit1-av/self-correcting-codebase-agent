"""FastAPI service exposing the Self-Correcting Codebase Agent and evaluation endpoints."""

from __future__ import annotations

from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.agent.graph import run_self_correcting_fix
from src.eval.benchmark import EvalTask, evaluate_tasks

app = FastAPI(
    title="Self-Correcting Codebase Agent API",
    description="LangGraph Coder + Tester multi-agent bug-fixing service with Docker sandbox evaluation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class FixRequest(BaseModel):
    repo_dir: str = Field(..., description="Path to target Python repository")
    issue_description: str = Field(..., description="Bug report or failing behavior description")
    test_target: str = Field(default="", description="Optional pytest target file/node")
    max_retries: int = Field(default=3, ge=1, le=10)


class EvalTaskItem(BaseModel):
    task_id: str
    repo_dir: str
    issue_description: str
    test_target: str = ""


class EvalRequest(BaseModel):
    tasks: List[EvalTaskItem]
    max_retries: int = Field(default=3, ge=1, le=10)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "self-correcting-codebase-agent"}


@app.post("/fix")
def fix_bug(req: FixRequest) -> dict:
    result = run_self_correcting_fix(
        repo_dir=req.repo_dir,
        issue_description=req.issue_description,
        test_target=req.test_target,
        max_retries=req.max_retries,
    )
    return {
        "task_id": result.get("task_id"),
        "test_passed": result.get("test_passed", False),
        "attempts": result.get("attempt", 0),
        "latency_ms": result.get("latency_ms", 0.0),
        "target_file": result.get("target_file", ""),
        "test_feedback": result.get("test_feedback", ""),
        "history": result.get("history", []),
    }


@app.post("/evaluate")
def run_evaluation(req: EvalRequest) -> dict:
    tasks = [EvalTask(**t.model_dump()) for t in req.tasks]
    return evaluate_tasks(tasks, max_retries=req.max_retries)
