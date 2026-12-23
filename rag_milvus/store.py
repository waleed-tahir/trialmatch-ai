"""Milvus vector store wrapper with mandatory patient_id scalar isolation."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

from core.config import Settings, get_settings
from core.models import DocumentChunk
from llm_providers.base import EmbeddingProvider


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class ClinicalVectorStore(ABC):
    @abstractmethod
    def upsert_chunks(self, chunks: List[DocumentChunk]) -> int:
        ...

    @abstractmethod
    def search_patient_chunks(
        self,
        patient_id: str,
        query_text: str,
        top_k: int = 4,
    ) -> List[DocumentChunk]:
        """Strictly filter vector retrieval by `patient_id` so zero cross-patient leakage occurs."""


class InMemoryVectorStore(ClinicalVectorStore):
    """Zero-infra patient-scoped vector store for unit tests and local demos."""

    def __init__(self, embedder: EmbeddingProvider) -> None:
        self.embedder = embedder
        self._records: List[Tuple[DocumentChunk, List[float]]] = []

    def upsert_chunks(self, chunks: List[DocumentChunk]) -> int:
        if not chunks:
            return 0
        vectors = self.embedder.embed_texts([c.chunk_text for c in chunks])
        existing_ids = {rec[0].chunk_id for rec in self._records}
        added = 0
        for chunk, vec in zip(chunks, vectors):
            if chunk.chunk_id not in existing_ids:
                self._records.append((chunk, vec))
                added += 1
        return added

    def search_patient_chunks(
        self,
        patient_id: str,
        query_text: str,
        top_k: int = 4,
    ) -> List[DocumentChunk]:
        if not patient_id or not patient_id.strip():
            raise ValueError("Mandatory patient_id scalar filter cannot be empty.")

        query_vec = self.embedder.embed_query(query_text)
        scored: List[Tuple[float, DocumentChunk]] = []
        for chunk, vec in self._records:
            # Mandatory strict patient isolation
            if chunk.patient_id != patient_id:
                continue
            score = _cosine_similarity(query_vec, vec)
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        results: List[DocumentChunk] = []
        for score, chunk in scored[:top_k]:
            results.append(chunk.model_copy(update={"score": round(score, 4)}))
        return results


class MilvusVectorStore(ClinicalVectorStore):
    """Production Milvus Standalone vector store enforcing `patient_id == '<id>'` filter."""

    def __init__(
        self,
        embedder: EmbeddingProvider,
        settings: Optional[Settings] = None,
    ) -> None:
        self.embedder = embedder
        self.settings = settings or get_settings()
        self.collection_name = self.settings.milvus_collection

    def _get_collection(self):
        from pymilvus import Collection, connections  # type: ignore

        connections.connect(
            alias="default",
            host=self.settings.milvus_host,
            port=str(self.settings.milvus_port),
        )
        col = Collection(self.collection_name)
        col.load()
        return col

    def upsert_chunks(self, chunks: List[DocumentChunk]) -> int:
        if not chunks:
            return 0
        col = self._get_collection()
        vectors = self.embedder.embed_texts([c.chunk_text for c in chunks])
        entities = [
            [c.chunk_id for c in chunks],
            [c.patient_id for c in chunks],
            [c.doc_id for c in chunks],
            [c.doc_type for c in chunks],
            [c.doc_date for c in chunks],
            [c.chunk_text for c in chunks],
            vectors,
        ]
        col.upsert(entities)
        col.flush()
        return len(chunks)

    def search_patient_chunks(
        self,
        patient_id: str,
        query_text: str,
        top_k: int = 4,
    ) -> List[DocumentChunk]:
        if not patient_id or not patient_id.strip():
            raise ValueError("Mandatory patient_id scalar filter cannot be empty.")

        col = self._get_collection()
        query_vec = self.embedder.embed_query(query_text)
        safe_pid = patient_id.replace('"', "")
        expr = f'patient_id == "{safe_pid}"'

        results = col.search(
            data=[query_vec],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"ef": 64}},
            limit=top_k,
            expr=expr,
            output_fields=["chunk_id", "patient_id", "doc_id", "doc_type", "doc_date", "chunk_text"],
        )

        chunks: List[DocumentChunk] = []
        for hits in results:
            for hit in hits:
                ent = hit.entity
                chunks.append(
                    DocumentChunk(
                        chunk_id=ent.get("chunk_id"),
                        patient_id=ent.get("patient_id"),
                        doc_id=ent.get("doc_id"),
                        doc_type=ent.get("doc_type"),
                        doc_date=ent.get("doc_date"),
                        chunk_text=ent.get("chunk_text"),
                        score=round(float(hit.distance), 4),
                    )
                )
        return chunks
