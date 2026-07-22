"""RAG grounding store.

Agents must ground rewrites and citation checks in the author's actual
text rather than inventing content, so every chapter is chunked and
indexed here; agents retrieve the most relevant original passages before
writing. Backed by ChromaDB when available (per the platform's
technology stack), with an in-process lexical fallback so the app still
runs -- and stays testable -- without the optional dependency or a
network-fetched embedding model.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from app.core.config import get_settings


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(chunk_size - overlap, 1)
    for start in range(0, len(words), step):
        piece = words[start : start + chunk_size]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + chunk_size >= len(words):
            break
    return chunks


_WORD_RE = re.compile(r"[\w؀-ۿ]+")


def _tokenize(text: str) -> Counter:
    return Counter(w.lower() for w in _WORD_RE.findall(text))


class LexicalStore:
    """Term-overlap similarity fallback -- no external model/network needed."""

    def __init__(self) -> None:
        self._chunks: dict[int, list[Chunk]] = {}

    def reset_project(self, project_id: int) -> None:
        self._chunks[project_id] = []

    def add_chunks(self, project_id: int, chunks: list[Chunk]) -> None:
        self._chunks.setdefault(project_id, []).extend(chunks)

    def query(self, project_id: int, query_text: str, top_k: int = 5) -> list[str]:
        pool = self._chunks.get(project_id, [])
        if not pool:
            return []
        query_terms = _tokenize(query_text)
        if not query_terms:
            return [c.text for c in pool[:top_k]]
        scored = []
        for chunk in pool:
            terms = _tokenize(chunk.text)
            overlap = sum((query_terms & terms).values())
            scored.append((overlap, chunk))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [c.text for _, c in scored[:top_k]]


class ChromaStore:
    def __init__(self) -> None:
        import chromadb

        settings = get_settings()
        self._client = chromadb.PersistentClient(path=str(settings.chroma_dir))

    def _collection(self, project_id: int):
        return self._client.get_or_create_collection(name=f"project_{project_id}")

    def reset_project(self, project_id: int) -> None:
        try:
            self._client.delete_collection(name=f"project_{project_id}")
        except Exception:
            pass

    def add_chunks(self, project_id: int, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        collection = self._collection(project_id)
        collection.upsert(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[c.metadata for c in chunks],
        )

    def query(self, project_id: int, query_text: str, top_k: int = 5) -> list[str]:
        collection = self._collection(project_id)
        if collection.count() == 0:
            return []
        result = collection.query(query_texts=[query_text], n_results=min(top_k, collection.count()))
        docs = result.get("documents") or [[]]
        return docs[0]


@dataclass
class VectorStore:
    _backend: object = field(default=None)

    def _get_backend(self):
        if self._backend is not None:
            return self._backend
        try:
            self._backend = ChromaStore()
        except Exception:
            self._backend = LexicalStore()
        return self._backend

    def reset_project(self, project_id: int) -> None:
        self._get_backend().reset_project(project_id)

    def index_chapters(self, project_id: int, chapters: list[tuple[int, str]]) -> None:
        """chapters: list of (chapter_id, text)."""
        self.reset_project(project_id)
        chunks: list[Chunk] = []
        for chapter_id, text in chapters:
            for i, piece in enumerate(chunk_text(text)):
                chunks.append(
                    Chunk(id=f"{chapter_id}-{i}", text=piece, metadata={"chapter_id": chapter_id})
                )
        self._get_backend().add_chunks(project_id, chunks)

    def relevant_context(self, project_id: int, query_text: str, top_k: int = 5) -> list[str]:
        return self._get_backend().query(project_id, query_text, top_k)


_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
