# Patient Data Isolation (TM-18)

## Design Guarantees
1. **Graph Isolation (`Neo4jGraphAdapter` / `InMemoryGraphAdapter`):**
   - Atomic fallback queries always scope strictly to `WHERE p.patient_id IN $patient_ids` with allowlist-validated IDs.
   - Single-patient evaluations query by exact bound `$pid` parameter.
2. **Vector Store Isolation (`MilvusVectorStore` / `InMemoryVectorStore`):**
   - `search_patient_chunks(patient_id, ...)` requires a non-empty, validated `patient_id` matching `^[A-Za-z0-9_-]{1,64}$`.
   - Milvus queries apply the mandatory scalar filter `patient_id == "<safe_pid>"` before returning top-`k` chunks.
   - No global unscoped chunk retrieval endpoint is exposed in the API.
3. **LLM Egress Isolation:**
   - When `DEPLOYMENT_MODE=sovereign`, cloud adapters (`bedrock`, `cohere`) cannot be instantiated or invoked; `SovereignModeViolationError` halts execution immediately.
4. **PDF Serving Isolation:**
   - Only generated synthetic reports inside `data/generated/pdfs/` matching `^DOC-[A-Za-z0-9-]{1,60}$` can be served.
