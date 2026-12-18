from pathlib import Path
from src.rag.ast_chunker import chunk_python_file


def test_chunk_python_file_extracts_functions(tmp_path: Path):
    sample = tmp_path / "sample.py"
    sample.write_text(
        "def alpha(x):\n    return x + 1\n\nclass Beta:\n    def method(self):\n        pass\n",
        encoding="utf-8",
    )
    chunks = chunk_python_file(sample, repo_root=tmp_path)
    names = [c.symbol_name for c in chunks]
    assert names == ["alpha", "Beta"]
    assert chunks[0].node_type == "function"
    assert chunks[1].node_type == "class"
