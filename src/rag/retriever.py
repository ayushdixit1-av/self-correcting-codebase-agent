"""ChromaDB-backed code chunk indexer and retriever."""

from __future__ import annotations

from pathlib import Path
from typing import List

from src.config import settings
from src.rag.ast_chunker import CodeChunk, chunk_repository


class CodeRetriever:
    """Indexes AST code chunks in ChromaDB and retrieves top-k relevant functions."""

    def __init__(self, collection_name: str | None = None, persist_dir: str | None = None) -> None:
        self.collection_name = collection_name or settings.chroma_collection
        self.persist_dir = persist_dir or settings.chroma_persist_dir
        self._chunks: List[CodeChunk] = []
        self._collection = None

        try:
            import chromadb

            client = chromadb.PersistentClient(path=self.persist_dir)
            self._collection = client.get_or_create_collection(name=self.collection_name)
        except Exception:
            # Graceful fallback to in-memory keyword scoring if ChromaDB is unavailable
            self._collection = None

    def index_repository(self, repo_dir: str | Path) -> int:
        """Chunk and index all Python files in repo_dir."""
        self._chunks = chunk_repository(repo_dir)
        if not self._chunks:
            return 0

        if self._collection is not None:
            self._collection.upsert(
                ids=[c.chunk_id for c in self._chunks],
                documents=[f"{c.symbol_name}\n{c.docstring}\n{c.source}" for c in self._chunks],
                metadatas=[c.to_metadata() for c in self._chunks],
            )
        return len(self._chunks)

    def retrieve(self, query: str, top_k: int = 3) -> List[dict]:
        """Return top-k relevant code chunks for a bug description or traceback."""
        if self._collection is not None and self._chunks:
            results = self._collection.query(query_texts=[query], n_results=min(top_k, len(self._chunks)))
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            ids = results.get("ids", [[]])[0]
            return [
                {"chunk_id": cid, "metadata": meta, "source": doc}
                for cid, meta, doc in zip(ids, metas, docs)
            ]

        # Lightweight lexical fallback
        query_terms = set(query.lower().split())
        scored = []
        for chunk in self._chunks:
            haystack = f"{chunk.symbol_name} {chunk.file_path} {chunk.source}".lower()
            score = sum(1 for term in query_terms if term in haystack)
            scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {"chunk_id": c.chunk_id, "metadata": c.to_metadata(), "source": c.source}
            for _, c in scored[:top_k]
        ]
