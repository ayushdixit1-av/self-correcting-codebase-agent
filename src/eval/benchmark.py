"""Task-level evaluation tracking pass@1 rate and per-fix latency."""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

from src.agent.graph import run_self_correcting_fix


@dataclass
class EvalTask:
    task_id: str
    repo_dir: str
    issue_description: str
    test_target: str = ""


@dataclass
class TaskEvalResult:
    task_id: str
    passed: bool
    pass_at_1: bool
    attempts: int
    latency_ms: float
    feedback: str


def evaluate_tasks(tasks: List[EvalTask], max_retries: int = 3) -> dict:
    """Run each task in an isolated temp copy and compute pass@1 and average latency."""
    results: List[TaskEvalResult] = []

    for task in tasks:
        with tempfile.TemporaryDirectory() as tmpdir:
            work_repo = Path(tmpdir) / "repo"
            shutil.copytree(task.repo_dir, work_repo)
            state = run_self_correcting_fix(
                repo_dir=str(work_repo),
                issue_description=task.issue_description,
                test_target=task.test_target,
                max_retries=max_retries,
                task_id=task.task_id,
            )
            passed = bool(state.get("test_passed", False))
            attempts = int(state.get("attempt", 0))
            results.append(
                TaskEvalResult(
                    task_id=task.task_id,
                    passed=passed,
                    pass_at_1=(passed and attempts == 1),
                    attempts=attempts,
                    latency_ms=float(state.get("latency_ms", 0.0)),
                    feedback=str(state.get("test_feedback", "")),
                )
            )

    total = len(results)
    pass_at_1_rate = round(sum(1 for r in results if r.pass_at_1) / total, 4) if total else 0.0
    solve_rate = round(sum(1 for r in results if r.passed) / total, 4) if total else 0.0
    avg_latency_ms = round(sum(r.latency_ms for r in results) / total, 2) if total else 0.0

    return {
        "total_tasks": total,
        "pass_at_1_rate": pass_at_1_rate,
        "overall_solve_rate": solve_rate,
        "avg_latency_ms": avg_latency_ms,
        "results": [asdict(r) for r in results],
    }
