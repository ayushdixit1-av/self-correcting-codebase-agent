"""LangGraph nodes: Retriever, Coder, and Tester."""

from __future__ import annotations

from pathlib import Path

from src.config import settings
from src.rag.retriever import CodeRetriever
from src.sandbox.docker_runner import run_pytest_sandboxed


def retrieve_context_node(state: dict) -> dict:
    """Index repository AST chunks into ChromaDB and retrieve relevant functions."""
    retriever = CodeRetriever()
    retriever.index_repository(state["repo_dir"])
    query = f"{state['issue_description']}\n{state.get('test_feedback', '')}".strip()
    chunks = retriever.retrieve(query, top_k=3)

    target_file = ""
    for chunk in chunks:
        fp = chunk.get("metadata", {}).get("file_path", "")
        if fp and not Path(fp).name.startswith("test_"):
            target_file = fp
            break
    if not target_file and chunks:
        target_file = chunks[0].get("metadata", {}).get("file_path", "")

    return {
        "retrieved_chunks": chunks,
        "target_file": target_file,
    }


def _generate_patch_with_llm(issue: str, file_content: str, feedback: str) -> str | None:
    """Use OpenAI via LangChain if OPENAI_API_KEY is configured."""
    if not settings.openai_api_key:
        return None
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(model=settings.llm_model, temperature=0, api_key=settings.openai_api_key)
        prompt = (
            "You are a senior Python engineer. Return ONLY the complete corrected Python file "
            "without markdown fences.\n\n"
            f"Issue:\n{issue}\n\n"
            f"Test Feedback:\n{feedback or 'Initial attempt'}\n\n"
            f"Current File:\n{file_content}"
        )
        response = llm.invoke(prompt)
        code = str(response.content).strip()
        if code.startswith("```"):
            code = "\n".join(code.splitlines()[1:-1])
        return code
    except Exception:
        return None


def coder_node(state: dict) -> dict:
    """Generate and apply a targeted Python code patch based on retrieved context and traceback."""
    attempt = state.get("attempt", 0) + 1
    repo_dir = Path(state["repo_dir"])
    target_rel = state.get("target_file", "")
    history = list(state.get("history", []))

    if not target_rel:
        history.append({"attempt": attempt, "status": "no_target_file"})
        return {"attempt": attempt, "history": history}

    target_path = repo_dir / target_rel
    original_code = target_path.read_text(encoding="utf-8")
    feedback = state.get("test_feedback", "")

    patched_code = _generate_patch_with_llm(state["issue_description"], original_code, feedback)

    if patched_code is None:
        # Deterministic demo patcher when running offline without an LLM API key
        patched_code = original_code.replace("return a - b  # BUG", "return a + b")
        patched_code = patched_code.replace("if b == 0:\n        return 0  # BUG", "if b == 0:\n        raise ValueError('Cannot divide by zero')")

    if patched_code and patched_code != original_code:
        target_path.write_text(patched_code, encoding="utf-8")

    history.append(
        {
            "attempt": attempt,
            "target_file": target_rel,
            "feedback_seen": feedback[:200] if feedback else "initial",
        }
    )
    return {
        "attempt": attempt,
        "proposed_patch": patched_code or "",
        "history": history,
    }


def tester_node(state: dict) -> dict:
    """Execute Pytest inside the sandboxed Docker loop and parse structured tracebacks."""
    report = run_pytest_sandboxed(state["repo_dir"], state.get("test_target", ""))
    feedback = report.to_prompt_context()
    history = list(state.get("history", []))
    if history:
        history[-1]["passed"] = report.passed
        history[-1]["feedback"] = feedback

    return {
        "test_passed": report.passed,
        "test_feedback": feedback,
        "history": history,
    }
