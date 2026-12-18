"""Structured Pytest traceback parser for the Tester -> Coder feedback loop."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class FailureDetail:
    """Parsed details for a single failing test."""

    test_name: str
    error_type: str
    error_message: str
    file_path: str = ""
    line_number: int = 0


@dataclass
class TestReport:
    """Structured summary of a Pytest execution."""

    passed: bool
    total_passed: int
    total_failed: int
    failures: List[FailureDetail] = field(default_factory=list)
    raw_output: str = ""

    def to_prompt_context(self) -> str:
        """Format structured failure details for the Coder agent."""
        if self.passed:
            return f"All {self.total_passed} tests passed."
        lines = [f"Pytest failed ({self.total_failed} failed, {self.total_passed} passed):"]
        for f in self.failures:
            loc = f" at {f.file_path}:{f.line_number}" if f.file_path else ""
            lines.append(f"- {f.test_name}{loc} -> {f.error_type}: {f.error_message}")
        return "\n".join(lines)


_SUMMARY_RE = re.compile(r"(?:(\d+)\s+failed)?[,\s]*(?:(\d+)\s+passed)?")
_FAILED_LINE_RE = re.compile(r"^FAILED\s+([^\s]+)", re.MULTILINE)
_ERROR_RE = re.compile(r"^E\s+([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception|AssertionError)):\s*(.+)$", re.MULTILINE)
_LOC_RE = re.compile(r"^([^\s:]+\.py):(\d+):", re.MULTILINE)


def parse_pytest_output(output: str, return_code: int) -> TestReport:
    """Extract structured failure info from raw Pytest stdout/stderr."""
    passed_count = 0
    failed_count = 0

    for match in re.finditer(r"(\d+)\s+(passed|failed)", output):
        count, label = int(match.group(1)), match.group(2)
        if label == "passed":
            passed_count = count
        elif label == "failed":
            failed_count = count

    failed_tests = _FAILED_LINE_RE.findall(output)
    errors = _ERROR_RE.findall(output)
    locations = _LOC_RE.findall(output)

    failures: List[FailureDetail] = []
    for idx, test_name in enumerate(failed_tests):
        err_type, err_msg = errors[idx] if idx < len(errors) else ("AssertionError", "Test assertion failed")
        file_path, line_str = locations[idx] if idx < len(locations) else ("", "0")
        failures.append(
            FailureDetail(
                test_name=test_name,
                error_type=err_type,
                error_message=err_msg.strip(),
                file_path=file_path,
                line_number=int(line_str),
            )
        )

    return TestReport(
        passed=(return_code == 0 and failed_count == 0),
        total_passed=passed_count,
        total_failed=failed_count,
        failures=failures,
        raw_output=output,
    )
