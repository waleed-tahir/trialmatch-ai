# ADR-004: Option-B Fallback & Cross-Source Evidence Reconciliation

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Real clinical protocols frequently combine strict criteria with incomplete structured EHR fields. Running a single monolithic Cypher query fails brittlely whenever one criterion is missing, overly strict, or syntactically invalid — producing false zero-patient cohorts.

## Alternatives Considered
1. **Combined Cypher only** — fastest when complete, catastrophic false negatives on sparse EHRs.
2. **Always run every criterion independently via RAG** — eliminates false zeros, wastes latency/LLM tokens on structured facts already verified in Neo4j.
3. **Option-B Combined-First + Decomposed Fallback + Reconciliation (Chosen)** — try the fast combined query first; on error or 0 hits, relax to `BASE_PRESCREEN`, run atomic `$patient_ids`-scoped queries, and escalate unresolved criteria (both cohort-wide and per-patient) to Milvus RAG.

## Decision
Adopt Option-B hybrid execution paired with an explicit 4-state reconciliation matrix (`MATCH`, `NO_MATCH`, `INSUFFICIENT_DATA`, `CONFLICT`) and 5-state epistemic evidence model (`POSITIVE`, `NEGATIVE`, `ABSENT_UNDOCUMENTED`, `INSUFFICIENT`, `CONTRADICTORY`).

## Trade-offs & Consequences
- **Pros:** High recall on incomplete EHRs, low latency on complete cohorts, explicit discrepancy alerts instead of silent overwrites.
- **Cons:** Requires clear per-`(patient_id, criterion_id)` decision tracing (`TM-11`) so reviewers understand why each criterion followed its path.
