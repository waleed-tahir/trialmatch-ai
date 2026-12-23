# ADR-003: Vector Retrieval with Milvus Standalone (Embedded Etcd + Local Storage)

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Unstructured progress notes, radiology reports, discharge summaries, and lab narratives require semantic vector retrieval with **mandatory scalar metadata filtering** (`patient_id == "<id>"`) to prevent cross-patient data leakage.

## Alternatives Considered
1. **FAISS (in-process)** — fast local vector search, lacks native scalar metadata filtering, persistence service, and multi-client concurrency.
2. **pgvector** — consolidates storage into Postgres, good for small/medium corpora, less specialized HNSW + scalar filter separation at high scale.
3. **Milvus Standalone with MinIO + external etcd** — standard multi-container deployment, heavier RAM footprint and fragile dependency on external MinIO Docker Hub availability.
4. **Milvus Standalone 2.4.15 embedded mode (Chosen)** — single container (`ETCD_USE_EMBED=true`, `COMMON_STORAGETYPE=local`), native HNSW cosine index + indexed scalar `patient_id` field, persistent volume, zero MinIO dependency.

## Decision
Run Milvus Standalone v2.4.15 in single-container embedded mode for reproducible local Docker evaluation, with `ClinicalVectorStore` enforcing `build_milvus_patient_filter()` and caching the loaded `Collection` handle.

## Trade-offs & Consequences
- **Pros:** Clean single-container Docker Compose, fast startup, strict scalar isolation, production-ready HNSW index.
- **Cons:** Enterprise multi-replica HA deployments would move back to distributed Milvus with dedicated object storage (e.g., S3/SeaweedFS) and external etcd.
