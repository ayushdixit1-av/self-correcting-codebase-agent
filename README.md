# Self-Correcting Codebase Agent

**AI Agents, Automated Bug-Fixing & Test Automation**

A LangGraph-based multi-agent system (**Coder + Tester**) that uses **AST-based code chunking** and **ChromaDB retrieval** to locate relevant Python functions, generate targeted patches, and validate fixes inside a **sandboxed Docker + Pytest execution loop** with structured traceback analysis and capped retries.

## Architecture

```
Bug Report ──▶ [AST Chunker + ChromaDB Retriever] ──▶ [Coder Agent]
                                                            │
                                                            ▼
[Evaluator (pass@1, latency)] ◀──(pass / max retries)── [Tester Agent (Docker + Pytest)]
                                        │                   │
                                        └─(structured traceback)─┘
```

## Key Features
- **AST-Based Code Chunking (`src/rag/ast_chunker.py`)**: Parses Python files into function- and class-level semantic chunks with line ranges and docstrings.
- **ChromaDB Retrieval (`src/rag/retriever.py`)**: Indexes repository chunks and retrieves top-k relevant symbols for any bug report or traceback.
- **LangGraph Multi-Agent Loop (`src/agent/graph.py`)**: Orchestrates `Retriever -> Coder -> Tester` with a conditional retry edge capped at `MAX_RETRIES`.
- **Sandboxed Docker Execution (`src/sandbox/docker_runner.py`)**: Runs `pytest` in an isolated `--network=none`, CPU/memory-capped container, parsing failures via `src/sandbox/traceback_parser.py`.
- **FastAPI & Evaluation (`src/api/main.py`, `src/eval/benchmark.py`)**: Exposes `/fix`, `/evaluate`, and `/health` while tracking `pass@1` rate and per-fix latency.

## Quickstart

```bash
pip install -r requirements.txt
cp .env.example .env
uvicorn src.api.main:app --reload
```

### Run Unit Tests
```bash
pytest tests/
```

### Example `/fix` Request
```bash
curl -X POST http://127.0.0.1:8000/fix \
  -H "Content-Type: application/json" \
  -d '{
    "repo_dir": "examples/buggy_math_pkg",
    "issue_description": "add() subtracts instead of adding and divide() returns 0 on zero divisor",
    "max_retries": 3
  }'
```

## Live Preview (GitHub Pages)
The `docs/` folder contains an interactive frontend showcase and live execution simulator ready for GitHub Pages (`.github/workflows/pages.yml`).
