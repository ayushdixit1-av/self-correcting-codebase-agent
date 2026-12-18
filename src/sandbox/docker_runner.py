"""Sandboxed Docker Pytest runner with local subprocess fallback."""

from __future__ import annotations

import subprocess
from pathlib import Path

from src.config import settings
from src.sandbox.traceback_parser import TestReport, parse_pytest_output


def run_pytest_sandboxed(repo_dir: str | Path, test_target: str = "") -> TestReport:
    """Execute Pytest inside an isolated Docker container (network disabled, capped resources)."""
    repo_path = Path(repo_dir).resolve()
    target_arg = test_target or "."

    if settings.use_docker_sandbox:
        cmd = [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--cpus=1.0",
            "--memory=512m",
            "-v",
            f"{repo_path}:/workspace",
            "-w",
            "/workspace",
            settings.docker_image,
            "sh",
            "-c",
            f"pip install -q pytest >/dev/null 2>&1 && pytest -q --tb=short {target_arg}",
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=settings.docker_timeout_sec,
            )
            combined = f"{proc.stdout}\n{proc.stderr}".strip()
            return parse_pytest_output(combined, proc.returncode)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Fall back to local pytest if Docker daemon is unavailable in local demo mode
            pass

    proc = subprocess.run(
        ["pytest", "-q", "--tb=short", target_arg],
        cwd=str(repo_path),
        capture_output=True,
        text=True,
        timeout=settings.docker_timeout_sec,
    )
    combined = f"{proc.stdout}\n{proc.stderr}".strip()
    return parse_pytest_output(combined, proc.returncode)
