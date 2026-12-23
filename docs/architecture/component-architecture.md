# Component Architecture (TM-16)

| Module | Responsibility | Key Files |
| --- | --- | --- |
| `ingestion/` | Fetches studies from ClinicalTrials.gov API v2 with local fallback fixtures. | `clinicaltrials_client.py`, `mock_trials.json` |
| `criteria_parser/` | Prompts configured LLM to emit Pydantic-validated intermediate JSON with error-feedback retries. | `criteria_parser.py` |
| `core/` | Canonical models, operator semantics (`TM-01`), temporal policies (`TM-02`), identifier allowlists (`TM-06`), and sovereign-mode config guard. | `models.py`, `operators.py`, `security.py`, `config.py` |
| `classifier/` | Strictly deterministic, zero-LLM rule router backed by declarative `Neo4jSchemaRegistry`. | `schema_registry.py`, `rule_classifier.py` |
| `cypher_builder/` | Compiles `BASE_PRESCREEN` / `STRUCTURED` criteria into parameterized Neo4j 5 Cypher with negative-status and timeframe filtering. | `compiler.py` |
| `nlp_serializer/` | Deterministically converts intermediate criterion JSON into unambiguous NLP statements for RAG queries. | `serializer.py` |
| `rag_milvus/` | Document chunker, Milvus Standalone vector store (mandatory `patient_id` filter + cached collection handle), and quote-verifying LLM verifier (`TM-12`). | `chunker.py`, `store.py`, `verifier.py` |
| `reconciliation/` | Graph adapter interface (`Neo4jGraphAdapter` & `InMemoryGraphAdapter`), Option-B hybrid executor, patient-aware RAG escalation (`TM-04`), and conflict reconciliation. | `neo4j_adapter.py`, `engine.py` |
| `llm_providers/` | Dual-mode cloud/sovereign provider interfaces and factory enforcing zero-egress guards. | `base.py`, `cloud.py`, `sovereign.py`, `mock.py`, `factory.py` |
| `prompts/` | Framework-agnostic YAML/Jinja2 prompt registry with pluggable `PromptAdapter` interface. | `registry.py`, `default/*.yaml`, `adapters/langchain_adapter.py` |
| `api/` | FastAPI service with structured `ErrorEnvelope`, liveness/readiness probes, SSE interpretation stream, PDF base64 endpoint, and demo RBAC (`TM-14`, `TM-15`). | `main.py` |
| `frontend/` | Role-based React + TypeScript + Tailwind dashboard with static GitHub Pages fallback adapter (`demoApi.ts`) and inline `pdfjs-dist` canvas viewer. | `src/App.tsx`, `src/components/*`, `src/utils/demoApi.ts` |
