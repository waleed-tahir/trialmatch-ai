# ADR-001: Hybrid Neuro-Symbolic Architecture

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Clinical trial eligibility criteria mix strict quantitative rules (age ranges, lab cutoffs, ICD-10 diagnoses) with unstructured clinical nuances (ECOG status, RECIST CT lesions, narrative exclusions). Pure LLM pipelines hallucinate numeric comparisons and lack auditability; pure SQL/Cypher pipelines miss critical findings trapped in clinical notes and return false zero-patient results.

## Alternatives Considered
1. **Pure LLM over full EHR dumps** — high cost, context limits, non-deterministic numeric comparisons, weak regulatory auditability.
2. **Pure SQL/FHIR rule engine** — accurate for discrete fields, blind to free-text radiology/progress notes and manual trial parsing bottlenecks.
3. **Hybrid Neuro-Symbolic (Chosen)** — LLM parses natural language into strict intermediate JSON and evaluates narrative excerpts; deterministic rules handle schema routing, operator evaluation, temporal slicing, and Cypher execution.

## Decision
Adopt a 5-stage hybrid neuro-symbolic pipeline with strict Pydantic intermediate contracts between LLM and deterministic stages.

## Trade-offs & Consequences
- **Pros:** Auditable, reproducible, lower LLM token spend, deterministic boundary math, explicit conflict detection.
- **Cons:** Higher architectural surface area (two data stores + schema registry + reconciliation matrix) requiring conformance tests (`TM-07`).
