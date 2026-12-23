# System Overview (TM-16)

TrialMatch Clinical is a clean-room, open-source **hybrid neuro-symbolic clinical trial patient matching engine**. It pairs deterministic knowledge-graph reasoning (**Neo4j**) with patient-scoped semantic retrieval (**Milvus Standalone**) and schema-validated LLM parsing/verification to shortlist patients while surfacing conflicts and incomplete records transparently.

## System Context

- **Actors:**
  - *Clinician (Doctor View)* — reviews plain-language eligibility interpretations, shortlisted cohorts (`% Criteria Met`), enriched medical charts, inline clinical PDFs, and discrepancy alerts without developer jargon.
  - *AI Engineer / Admin (Developer View)* — inspects intermediate JSON, deterministic routing tags, compiled Cypher queries, Milvus RAG excerpts, evaluation benchmarks, Docker health, and execution traces.
- **External Systems:**
  - *ClinicalTrials.gov API v2* — source of live protocol metadata and raw `eligibilityCriteria` (with local fallback cache for deterministic tests/demos).
  - *LLM & Embedding Providers* — pluggable dual-mode adapters (`cloud`: AWS Bedrock / Cohere; `sovereign`: Ollama / vLLM / `sentence-transformers` / deterministic mock).

## Core Architectural Principles

1. **Neuro-Symbolic Separation:** LLMs handle messy natural-language extraction and narrative reading; deterministic code owns schema classification, operator evaluation, temporal slicing, and Cypher compilation.
2. **Fail-Safe Retrieval (Option-B Fallback):** If a combined structured query fails or returns zero patients, the engine relaxes to base pre-screening and evaluates remaining criteria atomically, escalating missing/unresolved pairs to patient-scoped RAG.
3. **Epistemic Honesty (TM-03):** Absent structured records are tracked as `ABSENT_UNDOCUMENTED`, never silently conflated with confirmed clinical negatives.
4. **Zero-Egress Sovereign Option:** `DEPLOYMENT_MODE=sovereign` blocks outbound cloud LLM and embedding calls at runtime.
5. **Clinician Auditability:** Every verdict carries `EvidenceProvenance` and an ordered `DecisionTraceStep` trail.

See also: [Component Architecture](component-architecture.md) · [Data Flow](data-flow.md) · [Main Architecture SVG](../architecture.svg)
