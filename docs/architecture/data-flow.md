# Data Flow & Execution Sequences (TM-16)

## Primary Path (`COMBINED_QUERY`)
1. Client requests `POST /api/match` with `nct_id`.
2. `ClinicalTrialsClient` loads study metadata and raw `eligibilityCriteria`.
3. `CriteriaParser` parses raw text into validated `ParsedCriteriaPayload` JSON.
4. `RuleBasedCriteriaClassifier` assigns every criterion a deterministic tag:
   - `BASE_PRESCREEN` — demographics, primary inclusion condition, baseline inclusion medication.
   - `STRUCTURED` — registered Neo4j entities/labs/exclusions.
   - `UNSTRUCTURED` — imaging, ECOG, narrative nuances, unregistered entities.
5. `CypherQueryBuilder` compiles `BASE_PRESCREEN` + `STRUCTURED` into one parameterized Cypher query.
6. If Neo4j returns `>= 1` patient, the shortlist proceeds directly to per-patient evaluation, RAG cross-checks, and Stage 5 reconciliation.

## Fallback Path (`FALLBACK_PRESCREEN` — Option B)
Triggered automatically if the combined Cypher query raises an error **or** returns `0` patients:
1. `CypherQueryBuilder.build_prescreen_query()` executes a relaxed query using only `BASE_PRESCREEN` criteria.
2. Each remaining `STRUCTURED` criterion runs as an atomic parameterized query scoped strictly to `WHERE p.patient_id IN $patient_ids`.
3. Any criterion failing or returning `0` cohort hits is escalated (`COHORT_ESCALATED`).
4. During per-patient reconciliation, any individual `(patient_id, criterion_id)` with `ABSENT_UNDOCUMENTED` / `INSUFFICIENT_DATA` is **independently escalated** (`PATIENT_RECORD_MISSING`) to patient-scoped Milvus RAG even if other patients matched structured Cypher.

## Unstructured RAG & Grounding Flow
1. `serialize_criterion_to_nlp()` converts criterion JSON deterministically into a clear natural-language statement.
2. `MilvusVectorStore.search_patient_chunks()` enforces `validate_patient_id()` and scalar equality filter `patient_id == "<safe_pid>"`.
3. `UnstructuredRAGVerifier` calls the LLM and runs `verify_quoted_snippets()` verbatim against retrieved chunks before building `EvidenceProvenance`.
4. `HybridMatchingEngine._reconcile()` resolves structured vs. unstructured evidence into `MATCH`, `NO_MATCH`, `INSUFFICIENT_DATA`, or `CONFLICT`, recording every step in `decision_trace`.
