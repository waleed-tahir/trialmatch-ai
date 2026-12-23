# Security Threat Model (TM-18)

References: [OWASP RAG Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html) · [OWASP LLM01 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

## Trust Boundaries
1. **Browser ↔ FastAPI Backend** — untrusted query parameters, headers, and path identifiers (`nct_id`, `patient_id`, `doc_id`).
2. **FastAPI ↔ Neo4j / Milvus** — database filter/query boundary enforcing parameterization and tenant/patient isolation.
3. **Retrieved Clinical Text ↔ LLM** — clinical notes and trial protocols are *untrusted data* that may carry prompt-injection patterns or hallucination triggers.
4. **Local Process ↔ External Cloud Providers** — egress boundary governed by `DEPLOYMENT_MODE=sovereign`.
5. **Public Static Demo (GitHub Pages)** — strictly read-only synthetic snapshots; zero backend, zero real PHI, zero credentials.

## Threat-to-Control Matrix

| Threat | Risk | Implemented Control | Verification Test |
| --- | --- | --- | --- |
| **Cross-patient RAG leakage** | High | Mandatory `build_milvus_patient_filter()` allowlist validator (`core/security.py`) enforced on every `MilvusVectorStore` & `InMemoryVectorStore` query (`rag_milvus/store.py`). | `tests/security/test_query_security.py`, `tests/test_pipeline_and_reconciliation.py` |
| **Cypher / Milvus filter injection** | High | Strict identifier regex allowlists (`validate_identifier`, `validate_criterion_id`, `validate_patient_id`) + bound `$param` Cypher everywhere (`cypher_builder/compiler.py`). | `tests/security/test_query_security.py` |
| **Path traversal on PDF endpoints** | High | `validate_doc_id()` blocks `..`, `/`, `\`, and non-`DOC-*` names on both `/api/documents/{doc_id}/pdf` and `/content` (`api/main.py`). | `tests/security/test_query_security.py`, `tests/unit/test_verifier_and_api.py` |
| **Unauthorized cloud data egress** | High | `Settings.assert_outbound_allowed()` raises `SovereignModeViolationError` on any `bedrock`/`cohere` call when `DEPLOYMENT_MODE=sovereign`. | `tests/test_sovereign_guard.py` |
| **LLM quote hallucination** | Medium | `verify_quoted_snippets()` checks quoted excerpts verbatim against retrieved chunks before building provenance; unverified quotes are isolated and confidence capped at `0.25`. | `tests/unit/test_failure_modes.py` |
| **Malformed LLM output / invalid enums** | Medium | Pydantic strict validation with retry loop (`criteria_parser/criteria_parser.py`); invalid verifier enums resolve to `INSUFFICIENT_DATA`. | `tests/unit/test_failure_modes.py` |
| **Unauthorized admin API access (demo)** | Medium | Server-side `require_admin_role` dependency (`X-Demo-Role: admin`) protects `/api/admin/*`, returning `403` otherwise (`api/main.py`). | `tests/unit/test_verifier_and_api.py` |
| **Prompt injection via retrieved clinical notes** | Medium | System prompts delimit clinical excerpts as data; strict JSON output schema + quote verification limits blast radius. *(Enterprise hardening: dedicated guardrail classifier + sandboxed extraction.)* | Documented gap (`docs/limitations.md`) |
