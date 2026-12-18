"""AST-based Python code chunker for function- and class-level retrieval."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class CodeChunk:
    """Represents a semantic unit of Python source code."""

    chunk_id: str
    file_path: str
    symbol_name: str
    node_type: str  # "function" | "async_function" | "class" | "module"
    start_line: int
    end_line: int
    source: str
    docstring: str = ""

    def to_metadata(self) -> dict:
        return {
            "file_path": self.file_path,
            "symbol_name": self.symbol_name,
            "node_type": self.node_type,
            "start_line": self.start_line,
            "end_line": self.end_line,
        }


def chunk_python_file(file_path: str | Path, repo_root: str | Path | None = None) -> List[CodeChunk]:
    """Parse a Python file using AST and extract top-level functions and classes."""
    path = Path(file_path)
    source_text = path.read_text(encoding="utf-8")
    lines = source_text.splitlines()
    rel_path = str(path.relative_to(repo_root)) if repo_root else str(path)

    tree = ast.parse(source_text, filename=str(path))
    chunks: List[CodeChunk] = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = node.lineno
            end = getattr(node, "end_lineno", start)
            snippet = "\n".join(lines[start - 1 : end])
            doc = ast.get_docstring(node) or ""
            node_type = (
                "class"
                if isinstance(node, ast.ClassDef)
                else "async_function"
                if isinstance(node, ast.AsyncFunctionDef)
                else "function"
            )
            chunks.append(
                CodeChunk(
                    chunk_id=f"{rel_path}::{node.name}:{start}-{end}",
                    file_path=rel_path,
                    symbol_name=node.name,
                    node_type=node_type,
                    start_line=start,
                    end_line=end,
                    source=snippet,
                    docstring=doc,
                )
            )

    if not chunks and source_text.strip():
        chunks.append(
            CodeChunk(
                chunk_id=f"{rel_path}::<module>:1-{len(lines)}",
                file_path=rel_path,
                symbol_name="<module>",
                node_type="module",
                start_line=1,
                end_line=len(lines),
                source=source_text,
            )
        )

    return chunks


def chunk_repository(repo_dir: str | Path) -> List[CodeChunk]:
    """Recursively chunk all Python files in a repository."""
    root = Path(repo_dir)
    all_chunks: List[CodeChunk] = []
    for py_file in sorted(root.rglob("*.py")):
        if any(part.startswith(".") or part in {"venv", "__pycache__", "node_modules"} for part in py_file.parts):
            continue
        all_chunks.extend(chunk_python_file(py_file, repo_root=root))
    return all_chunks
