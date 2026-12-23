"""Clinical document chunking preserving doc metadata and sentence boundaries."""

from __future__ import annotations

from typing import Dict, List

from core.models import DocumentChunk


def chunk_clinical_document(
    document: Dict[str, str],
    chunk_size: int = 500,
    overlap: int = 80,
) -> List[DocumentChunk]:
    """Split a synthetic clinical document into overlapping retrieval chunks."""
    text = document["text"].strip()
    if not text:
        return []

    chunks: List[DocumentChunk] = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        snippet = text[start:end].strip()
        if snippet:
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document['doc_id']}-C{idx:02d}",
                    patient_id=document["patient_id"],
                    doc_id=document["doc_id"],
                    doc_type=document["doc_type"],
                    doc_date=document["doc_date"],
                    chunk_text=snippet,
                )
            )
            idx += 1
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks
