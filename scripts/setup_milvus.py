"""Automated Milvus Standalone collection setup, indexing, and synthetic document ingestion."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.config import get_settings  # noqa: E402
from llm_providers.factory import get_embedding_provider  # noqa: E402
from rag_milvus.chunker import chunk_clinical_document  # noqa: E402
from scripts.generate_synthetic_data import OUTPUT_DIR, build_synthetic_dataset  # noqa: E402


def wait_for_milvus(host: str, port: int, timeout_s: int = 120) -> None:
    from pymilvus import connections, utility  # type: ignore

    start = time.time()
    while time.time() - start < timeout_s:
        try:
            connections.connect(alias="default", host=host, port=str(port))
            _ = utility.list_collections()
            print("Milvus Standalone is ready.")
            return
        except Exception:
            time.sleep(3)
    raise TimeoutError(f"Milvus did not become ready within {timeout_s} seconds.")


def load_documents() -> list:
    path = OUTPUT_DIR / "documents.json"
    if path.exists():
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    _, documents = build_synthetic_dataset()
    return documents


def main() -> int:
    from pymilvus import (  # type: ignore
        Collection,
        CollectionSchema,
        DataType,
        FieldSchema,
        utility,
    )

    cfg = get_settings()
    wait_for_milvus(cfg.milvus_host, cfg.milvus_port)

    embedder = get_embedding_provider(cfg)
    dim = embedder.dimension
    col_name = cfg.milvus_collection

    if not utility.has_collection(col_name):
        fields = [
            FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, is_primary=True, max_length=128),
            FieldSchema(name="patient_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_type", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_date", dtype=DataType.VARCHAR, max_length=32),
            FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=4096),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=dim),
        ]
        schema = CollectionSchema(
            fields=fields,
            description="Patient-scoped clinical trial unstructured document chunks.",
        )
        col = Collection(name=col_name, schema=schema)
        col.create_index(
            field_name="embedding",
            index_params={
                "metric_type": "COSINE",
                "index_type": "HNSW",
                "params": {"M": 16, "efConstruction": 200},
            },
        )
        col.create_index(field_name="patient_id", index_name="idx_patient_id")
        print(f"Created Milvus collection '{col_name}' (dim={dim}, HNSW COSINE + scalar patient_id index).")
    else:
        col = Collection(name=col_name)
        print(f"Using existing Milvus collection '{col_name}'.")

    docs = load_documents()
    chunks = []
    for doc in docs:
        chunks.extend(chunk_clinical_document(doc))

    vectors = embedder.embed_texts([c.chunk_text for c in chunks])
    col.upsert(
        [
            [c.chunk_id for c in chunks],
            [c.patient_id for c in chunks],
            [c.doc_id for c in chunks],
            [c.doc_type for c in chunks],
            [c.doc_date for c in chunks],
            [c.chunk_text for c in chunks],
            vectors,
        ]
    )
    col.flush()
    col.load()
    print(f"Inserted {len(chunks)} chunks from {len(docs)} clinical documents into '{col_name}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
