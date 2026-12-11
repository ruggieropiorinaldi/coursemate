"""Vector store adapters.

ChromaVectorStore: adapter for the ChromaDB server (default).
InMemoryVectorStore: simple adapter with no server, useful for tests and
for trying the system without ChromaDB.
"""
import math
import time

from app.domain.entities import Chunk, RetrievedChunk
from app.domain.ports import VectorStore


class ChromaVectorStore(VectorStore):
    def __init__(self, host: str, port: int, collection: str):
        import chromadb  # imported here, so the tests do not need ChromaDB
        from chromadb.config import Settings as ChromaSettings

        # When Docker starts everything together, ChromaDB may need a few seconds
        # to be ready: try to connect for up to 30 seconds before giving up.
        for attempt in range(30):
            try:
                self.client = chromadb.HttpClient(
                    host=host, port=port, settings=ChromaSettings(anonymized_telemetry=False)
                )
                # "cosine" distance: later, similarity = 1 - distance
                self.collection = self.client.get_or_create_collection(
                    name=collection, metadata={"hnsw:space": "cosine"}
                )
                return
            except Exception:
                if attempt == 29:
                    raise
                time.sleep(1)

    def add(self, chunks: list[Chunk], vectors: list[list[float]]):
        if not chunks:
            return
        self.collection.upsert(
            ids=[c.id for c in chunks],
            embeddings=vectors,
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "course_id": c.course_id,
                    "document_id": c.document_id,
                    "filename": c.filename,
                    "page": c.page,
                }
                for c in chunks
            ],
        )

    def search(self, course_id: int, vector: list[float], k: int) -> list[RetrievedChunk]:
        result = self.collection.query(
            query_embeddings=[vector],
            n_results=k,
            where={"course_id": course_id},
            include=["documents", "metadatas", "distances"],
        )
        out: list[RetrievedChunk] = []
        for cid, text, meta, dist in zip(
            result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            chunk = Chunk(
                id=cid,
                course_id=int(meta["course_id"]),
                document_id=int(meta["document_id"]),
                filename=str(meta["filename"]),
                page=int(meta["page"]),
                text=text,
            )
            out.append(RetrievedChunk(chunk=chunk, score=max(0.0, 1.0 - float(dist))))
        return out

    def delete_document(self, document_id: int):
        self.collection.delete(where={"document_id": document_id})


class InMemoryVectorStore(VectorStore):
    def __init__(self):
        self._items: list[tuple[Chunk, list[float]]] = []

    def add(self, chunks: list[Chunk], vectors: list[list[float]]):
        ids = {c.id for c in chunks}
        self._items = [(c, v) for c, v in self._items if c.id not in ids]
        self._items.extend(zip(chunks, vectors))

    def search(self, course_id: int, vector: list[float], k: int) -> list[RetrievedChunk]:
        scored = [
            RetrievedChunk(chunk=c, score=max(0.0, _cosine(vector, v)))
            for c, v in self._items
            if c.course_id == course_id
        ]
        return sorted(scored, key=lambda r: r.score, reverse=True)[:k]

    def delete_document(self, document_id: int):
        self._items = [(c, v) for c, v in self._items if c.document_id != document_id]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0
