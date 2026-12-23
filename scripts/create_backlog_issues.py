"""Create the 3 Milestones, 8 Labels, and 22 Remediation Backlog Issues (TM-01..TM-22)
on `waleed-tahir/trialmatch-ai` via the GitHub REST API.

Reads the GitHub token strictly in-memory from Git Credential Manager
(`git credential fill`) and never prints or persists credentials.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Dict, List, Optional

import httpx

REPO = "waleed-tahir/trialmatch-ai"
API_BASE = f"https://api.github.com/repos/{REPO}"

LABELS = [
    {"name": "correctness", "color": "DC2626", "description": "Incorrect or inconsistent behavior"},
    {"name": "ai-engineering", "color": "0088CA", "description": "LLM, RAG and evaluation"},
    {"name": "data-engineering", "color": "0D9488", "description": "Clinical data and provenance"},
    {"name": "security", "color": "B45309", "description": "Isolation and trust boundaries"},
    {"name": "architecture", "color": "4F46E5", "description": "System design and ADRs"},
    {"name": "testing", "color": "16A34A", "description": "Automated verification"},
    {"name": "documentation", "color": "64748B", "description": "Technical explanations"},
    {"name": "portfolio", "color": "9333EA", "description": "Reproducibility and presentation"},
]

MILESTONES = [
    {
        "key": "M1",
        "title": "Milestone 1 — Correctness and trustworthiness",
        "description": "Highest priority implementation work: operator semantics, temporal logic, missing vs negative evidence, patient-aware RAG escalation, provenance, query security, and adapter conformance.",
    },
    {
        "key": "M2",
        "title": "Milestone 2 — Senior AI engineering maturity",
        "description": "High priority engineering rigor: labelled synthetic evaluation dataset, real metrics, confidence interpretation, decision tracing, claim verification, failure-mode tests, API hardening, and backend authorization.",
    },
    {
        "key": "M3",
        "title": "Milestone 3 — Architect-level evidence",
        "description": "System design communication: architecture docs & diagrams, ADRs, threat model, reproducible local deployment, CI workflow, static vs live demo clarity, and limitations.",
    },
]

ISSUES: List[Dict[str, object]] = [
    # --- Milestone 1: Correctness and trustworthiness ---
    {
        "id": "TM-01",
        "milestone": "M1",
        "phase": "Phase A — Establish correctness",
        "priority": "P0 (Critical)",
        "title": "Define and enforce criterion operator semantics",
        "labels": ["correctness", "testing"],
        "depends_on": [],
        "problem": "Advertised criterion operators (`EQ`, `NEQ`, `GT`, `GTE`, `LT`, `LTE`, `BETWEEN`, `EXISTS`, `NOT_EXISTS`, `IN`, `WITHIN_TIMEFRAME`) are not enforced with identical semantics across parsing (`criteria_parser/`), Cypher compilation (`cypher_builder/compiler.py`), and in-memory evaluation (`reconciliation/neo4j_adapter.py`). Unsupported or malformed operators may fall back silently instead of failing explicitly.",
        "implementation": "1. Define a single canonical operator specification in `core/operators.py` (arity, allowed value types, null handling, boundary inclusivity).\n2. Validate criterion operator + value compatibility in Pydantic (`core/models.py`).\n3. Enforce identical operator evaluation in `CypherQueryBuilder` and `InMemoryGraphAdapter`.\n4. Raise explicit `UnsupportedOperatorError` / `InvalidCriterionValueError` on unsupported operators or invalid inputs.",
        "acceptance": [
            "Every supported operator has documented semantics (including boundary inclusivity and type rules).",
            "Pydantic validation rejects incompatible operator/value combinations.",
            "Cypher compiler and in-memory adapter implement every advertised operator identically.",
            "Unsupported operators raise explicit errors rather than defaulting to `IS NOT NULL` or `True`.",
        ],
        "tests": [
            "Positive, negative, boundary, and invalid-input tests for every operator in `tests/unit/test_operators.py`.",
            "Malformed `BETWEEN` (wrong length / inverted bounds / non-numeric), empty `IN`, and unknown operator tests.",
        ],
    },
    {
        "id": "TM-02",
        "milestone": "M1",
        "phase": "Phase A — Establish correctness",
        "priority": "P0 (Critical)",
        "title": "Resolve temporal clinical observations consistently",
        "labels": ["correctness", "data-engineering", "testing"],
        "depends_on": ["TM-01"],
        "problem": "Historical vs. latest lab measurements and dated clinical observations can be evaluated differently across combined Cypher queries, per-patient atomic lookups, and in-memory evaluation (e.g., `EXISTS` matching any historical lab instead of the latest observation, or ignoring `timeframe` constraints).",
        "implementation": "1. Define explicit temporal resolution policy (`LATEST`, `ANY_IN_TIMEFRAME`, `ALL_IN_TIMEFRAME`) with default reference date.\n2. Update `CypherQueryBuilder` combined and atomic queries to select the same temporal slice (order by `date DESC LIMIT 1` or filter by timeframe).\n3. Align `InMemoryGraphAdapter` and `Neo4jGraphAdapter` observation selection logic.\n4. Support `WITHIN_TIMEFRAME` parsing (e.g., `last 6 months`, `within 12 weeks`) into structured day counts.",
        "acceptance": [
            "Combined and per-patient query paths return identical results for equivalent records.",
            "Conflicting historical lab values (old in-range vs. latest out-of-range) resolve deterministically according to policy.",
            "Timeframe constraints exclude stale observations consistently across adapters.",
        ],
        "tests": [
            "Test patient with multiple HbA1c/eGFR readings across dates (latest passes vs. latest fails).",
            "Test `WITHIN_TIMEFRAME` boundary dates (inside, exact boundary, outside).",
        ],
    },
    {
        "id": "TM-03",
        "milestone": "M1",
        "phase": "Phase A — Establish correctness",
        "priority": "P0 (Critical)",
        "title": "Distinguish missing evidence from negative evidence",
        "labels": ["correctness", "data-engineering"],
        "depends_on": ["TM-01"],
        "problem": "An absent `(:Condition)` or `(:Medication)` edge in Neo4j is currently treated as `NO_MATCH` (negative proof) rather than distinguishing undocumented/absent records from explicitly negated clinical facts.",
        "implementation": "1. Extend evidence states to distinguish `ABSENT` / `UNDOCUMENTED` / `INSUFFICIENT_DATA` from explicit `NEGATIVE` (`NO_MATCH`), `POSITIVE` (`MATCH`), and `CONFLICT`.\n2. Update `Neo4jGraphAdapter` and `InMemoryGraphAdapter` so missing structured conditions/medications report absence rather than asserting clinical negativity.\n3. Update `reconciliation/engine.py` reconciliation matrix so absent structured data + positive note is treated as *recovered evidence* (not a false contradiction) unless a negative assertion or conflicting discrete value exists.",
        "acceptance": [
            "A missing condition or medication edge is not automatically treated as proof that the patient does not have it.",
            "Explicitly documented negative assertions (e.g., `status='ruled_out'` or cardiology note denying HF) are distinguished from missing records.",
            "UI status/badges accurately surface `Absent / Undocumented` vs. `Confirmed Negative` vs. `Conflict`.",
        ],
        "tests": [
            "Unit tests verifying missing edge -> undocumented/insufficient rather than confirmed negative.",
            "Reconciliation tests distinguishing (a) missing structured + positive note vs. (b) negative structured + positive note (`CONFLICT`).",
        ],
    },
    {
        "id": "TM-04",
        "milestone": "M1",
        "phase": "Phase B — Make decisions trustworthy",
        "priority": "P0 (Critical)",
        "title": "Make RAG escalation patient- and criterion-aware",
        "labels": ["correctness", "ai-engineering", "testing"],
        "depends_on": ["TM-03"],
        "problem": "Cohort-level zero-hit escalation only triggers unstructured RAG when *zero* patients match an atomic structured query across the entire cohort. If Patient A matches a lab in Neo4j, Patient B's missing structured record for the same criterion may not be consistently escalated and reconciled.",
        "implementation": "1. Track unresolved `(patient_id, criterion_id)` pairs explicitly during Stage 4 execution.\n2. Escalate every unresolved `(patient_id, criterion_id)` pair to patient-scoped Milvus RAG even when other patients matched the structured query.\n3. Record exact escalation reason (`SCHEMA_UNSTRUCTURED`, `COHORT_QUERY_ERROR`, `COHORT_ZERO_HITS`, `PATIENT_RECORD_MISSING`, `CROSS_CHECK_POLICY`) in the trace.",
        "acceptance": [
            "One patient's successful structured match never prevents another patient's insufficient evidence from escalating to RAG.",
            "Pipeline trace exposes per-patient/per-criterion escalation counts and reasons.",
        ],
        "tests": [
            "Multi-patient test where PT-A has structured HbA1c and PT-B has missing HbA1c; assert PT-B escalates to RAG while PT-A uses structured evidence.",
        ],
    },
    {
        "id": "TM-05",
        "milestone": "M1",
        "phase": "Phase B — Make decisions trustworthy",
        "priority": "P1 (High)",
        "title": "Validate evidence provenance",
        "labels": ["data-engineering", "correctness"],
        "depends_on": ["TM-02", "TM-03"],
        "problem": "Evidence passed through reconciliation should preserve complete provenance metadata (source system, record/doc ID, timestamp/date, units, reference range, and verbatim excerpt/passage) without dropping fields during normalization.",
        "implementation": "1. Define a typed `EvidenceProvenance` model (`source_type`, `source_id`, `record_date`, `unit`, `value_raw`, `excerpt`, `retrieval_score`).\n2. Attach provenance to every `StructuredEvidence` and `UnstructuredEvidence` item.\n3. Add validation checks ensuring non-empty provenance on every `MATCH` / `NO_MATCH` / `CONFLICT` decision.",
        "acceptance": [
            "Every evidence-backed decision traces back to a concrete synthetic record or retrieved passage with source, timestamp, and units.",
            "Provenance survives serialization to API JSON and static demo snapshots.",
        ],
        "tests": [
            "Unit tests asserting every non-`INSUFFICIENT_DATA` reconciled criterion carries valid provenance fields.",
        ],
    },
    {
        "id": "TM-06",
        "milestone": "M1",
        "phase": "Phase B — Make decisions trustworthy",
        "priority": "P0 (Critical)",
        "title": "Secure database filter construction",
        "labels": ["security", "testing"],
        "depends_on": ["TM-01"],
        "problem": "Milvus scalar filter expressions (`expr = f'patient_id == \"{safe_pid}\"'`) rely on basic double-quote stripping rather than strict identifier validation and escaping. Cypher builder and API path handlers should also strictly validate identifiers and disallow injection payloads.",
        "implementation": "1. Add centralized identifier validator (`^[A-Za-z0-9_-]{1,64}$`) for `patient_id`, `doc_id`, `nct_id`, and `criterion_id`.\n2. Replace ad-hoc string stripping in `rag_milvus/store.py` with strict validated Milvus filter builder.\n3. Verify all Neo4j Cypher queries use bound parameters (`$param`) with zero user-input string interpolation.\n4. Add security tests covering quote injection, boolean-bypass attempts (`PT-1\" || patient_id != \"`), path traversal (`../`), and malformed IDs.",
        "acceptance": [
            "Malformed identifiers and injection-style inputs are rejected explicitly with validation errors.",
            "No input can alter Milvus filter scope or bypass `patient_id` isolation.",
            "Zero unparameterized user values appear in generated Cypher queries.",
        ],
        "tests": [
            "`tests/security/test_query_security.py` covering Milvus filter injection, Cypher parameter safety, and API path traversal.",
        ],
    },
    {
        "id": "TM-07",
        "milestone": "M1",
        "phase": "Phase A — Establish correctness",
        "priority": "P0 (Critical)",
        "title": "Establish adapter conformance tests",
        "labels": ["testing", "correctness", "architecture"],
        "depends_on": ["TM-01", "TM-02", "TM-03"],
        "problem": "`InMemoryGraphAdapter` and `Neo4jGraphAdapter` currently have separate ad-hoc logic and no shared behavioral contract test suite proving they agree on equivalent inputs.",
        "implementation": "1. Create a shared parameterized conformance test suite in `tests/conformance/test_graph_adapter_contract.py`.\n2. Run the exact same queries, operators, temporal cases, missing records, and negation assertions against `InMemoryGraphAdapter` (always) and `Neo4jGraphAdapter` (in Docker/integration CI).",
        "acceptance": [
            "Equivalent inputs produce identical semantic outcomes across both `InMemoryGraphAdapter` and `Neo4jGraphAdapter`.",
            "Any divergence in operator, temporal, or missing-data handling fails the contract suite immediately.",
        ],
        "tests": [
            "Parameterized pytest fixture testing both adapters across 15+ contract cases.",
        ],
    },

    # --- Milestone 2: Senior AI engineering maturity ---
    {
        "id": "TM-08",
        "milestone": "M2",
        "phase": "Phase C — Prove AI quality",
        "priority": "P1 (High)",
        "title": "Build a labelled synthetic evaluation dataset",
        "labels": ["ai-engineering", "data-engineering", "testing"],
        "depends_on": ["TM-03", "TM-05"],
        "problem": "The synthetic dataset includes engineered personas, but lacks a formal, versioned ground-truth label file mapping `(trial_id, patient_id, criterion_id)` to independently assigned expected outcomes for reproducible benchmarking.",
        "implementation": "1. Create `data/evaluation/ground_truth_labels.json` covering positive, negative, ambiguous, missing/undocumented, temporal-conflict, and cross-source-contradiction cases.\n2. Document labelling rubric and dataset distribution in `docs/evaluation/dataset-description.md`.",
        "acceptance": [
            "Dataset contains independently labelled `(trial_id, patient_id, criterion_id, expected_status, rationale)` entries.",
            "Includes positive, negative, ambiguous, missing, and contradictory cases across multiple trials.",
        ],
        "tests": [
            "Schema validation test ensuring every ground-truth label references valid synthetic patient/trial IDs and valid status enums.",
        ],
    },
    {
        "id": "TM-09",
        "milestone": "M2",
        "phase": "Phase C — Prove AI quality",
        "priority": "P1 (High)",
        "title": "Replace heuristic evaluation metrics",
        "labels": ["ai-engineering", "testing", "portfolio"],
        "depends_on": ["TM-08"],
        "problem": "The Admin **Evals & Logs** dashboard currently renders illustrative/heuristic metrics rather than computing precision, recall, F1, and confusion matrices from real pipeline predictions against ground-truth labels.",
        "implementation": "1. Build `scripts/run_evaluation.py` executing the pipeline against `data/evaluation/ground_truth_labels.json`.\n2. Compute per-class precision, recall, macro/weighted F1, conflict detection rate, fallback recovery rate, and full confusion matrix.\n3. Export reproducible results to `docs/evaluation/benchmark-results.md` and `frontend/public/demo-data/eval_results.json`.\n4. Wire `AdminEvalsLogs.tsx` to display the real computed metrics.",
        "acceptance": [
            "Precision, recall, F1, and confusion matrix are reproducible via a single documented command (`python scripts/run_evaluation.py`).",
            "UI displays computed benchmark results with dataset version and run timestamp.",
        ],
        "tests": [
            "`tests/evaluation/test_benchmark_runner.py` asserting metrics calculation and non-regression thresholds.",
        ],
    },
    {
        "id": "TM-10",
        "milestone": "M2",
        "phase": "Phase C — Prove AI quality",
        "priority": "P2 (Medium)",
        "title": "Separate matching confidence from probability",
        "labels": ["ai-engineering", "documentation"],
        "depends_on": ["TM-09"],
        "problem": "Confidence values returned by the mock/LLM verifier (e.g., `0.91`) or UI match scores can look like calibrated statistical probabilities when they are actually uncalibrated heuristic/self-reported scores.",
        "implementation": "1. Rename or clearly annotate heuristic scores in `core/models.py`, API responses, and UI labels (e.g., *Evidence Strength / Heuristic Score* vs. calibrated probability).\n2. Document exact formula/meaning in `docs/evaluation/methodology.md`.\n3. Omit calibration claims unless backed by measured reliability diagrams.",
        "acceptance": [
            "Confidence has a single documented interpretation across backend and UI.",
            "Uncalibrated heuristics are never presented as statistical enrollment probabilities.",
        ],
        "tests": [
            "Unit test verifying score bounds and deterministic rubric calculation.",
        ],
    },
    {
        "id": "TM-11",
        "milestone": "M2",
        "phase": "Phase C — Prove AI quality",
        "priority": "P1 (High)",
        "title": "Add end-to-end decision tracing",
        "labels": ["architecture", "ai-engineering", "data-engineering"],
        "depends_on": ["TM-04", "TM-05"],
        "problem": "While pipeline-level traces exist (`PipelineTrace`), reviewers should be able to inspect a structured, step-by-step decision trace for any individual `(patient_id, criterion_id)` pair from parsing through final reconciliation.",
        "implementation": "1. Add `DecisionTraceStep` list to `ReconciledCriterion` recording: parse output -> classifier rule -> Cypher query/result -> escalation decision -> NLP serialization -> Milvus retrieval IDs/scores -> LLM verdict -> reconciliation rule.\n2. Expose per-pair trace in API response and expandable trace timeline in Admin View.",
        "acceptance": [
            "A reviewer can inspect why any specific `(patient_id, criterion_id)` pair received its final outcome.",
            "Trace includes stage name, input summary, decision/rule applied, and output status.",
        ],
        "tests": [
            "Unit test verifying complete ordered trace steps on combined, fallback-escalated, and conflicted criteria.",
        ],
    },
    {
        "id": "TM-12",
        "milestone": "M2",
        "phase": "Phase B — Make decisions trustworthy",
        "priority": "P1 (High)",
        "title": "Verify RAG-generated explanations",
        "labels": ["ai-engineering", "correctness", "security"],
        "depends_on": ["TM-05"],
        "problem": "LLM-generated reasoning and quoted snippets from unstructured RAG are currently accepted as-is without verifying that quoted excerpts actually appear verbatim in retrieved patient chunks.",
        "implementation": "1. Add a deterministic `ExplanationVerifier` in `rag_milvus/verifier.py` checking that every `quoted_snippet.excerpt` is a substring (normalized) of the retrieved chunk matching `doc_id`.\n2. Mark unverified/unsupported claims explicitly (`verification_status: VERIFIED | PARTIAL | UNVERIFIED`) and downgrade or reject hallucinated quotes.",
        "acceptance": [
            "Quoted snippets not present in retrieved chunks are flagged or rejected automatically.",
            "Unsupported claims cannot silently appear as verified clinical evidence.",
        ],
        "tests": [
            "Unit tests injecting fabricated quote text and mismatched `doc_id` into mock LLM output; assert rejection/flagging.",
        ],
    },
    {
        "id": "TM-13",
        "milestone": "M2",
        "phase": "Phase C — Prove AI quality",
        "priority": "P1 (High)",
        "title": "Add failure-mode tests",
        "labels": ["testing", "correctness", "ai-engineering"],
        "depends_on": ["TM-04", "TM-12"],
        "problem": "Happy-path tests exist, but key real-world failure modes (Neo4j downtime, Milvus timeout, malformed LLM JSON after retries, empty retrieval, conflicting sources) need dedicated automated coverage.",
        "implementation": "1. Add `tests/unit/test_failure_modes.py` simulating: Neo4j connection error, Milvus search error, LLM returning invalid JSON across all retries, LLM returning invalid enum status, and empty document corpus.\n2. Ensure failures emit controlled statuses (`INSUFFICIENT_DATA` / explicit error) and diagnostic trace entries instead of silent false matches.",
        "acceptance": [
            "Dependency failures, malformed LLM outputs, and retrieval errors never produce false `MATCH` outcomes.",
            "Diagnostic reason is preserved in the pipeline trace.",
        ],
        "tests": [
            "5+ explicit failure-mode tests in `tests/unit/test_failure_modes.py`.",
        ],
    },
    {
        "id": "TM-14",
        "milestone": "M2",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P2 (Medium)",
        "title": "Strengthen API error handling",
        "labels": ["correctness", "security", "documentation"],
        "depends_on": ["TM-06"],
        "problem": "FastAPI endpoints (`api/main.py`) need consistent structured error envelopes, input validation, dependency readiness checks (separate `/api/health/live` vs. `/api/health/ready`), and predictable HTTP status codes when Neo4j/Milvus/LLM dependencies are unavailable.",
        "implementation": "1. Add Pydantic error schema and global exception handlers returning `{error_code, message, detail, request_id}`.\n2. Split liveness vs. readiness checks (verifying Neo4j Bolt & Milvus connectivity when `DATA_BACKEND=docker`).\n3. Validate `nct_id`, `patient_id`, and `doc_id` with FastAPI path constraints.",
        "acceptance": [
            "Invalid inputs return structured `400`/`422` responses with clear error codes.",
            "Unavailable dependencies return structured `503` readiness responses.",
            "OpenAPI docs reflect all error responses.",
        ],
        "tests": [
            "FastAPI `TestClient` tests covering invalid IDs, missing docs, and simulated dependency failures.",
        ],
    },
    {
        "id": "TM-15",
        "milestone": "M2",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P2 (Medium)",
        "title": "Add backend-side demo authorization",
        "labels": ["security", "architecture"],
        "depends_on": ["TM-14"],
        "problem": "Doctor vs. Admin/Developer role switching is currently enforced purely in frontend React state. Protected developer/debug endpoints should enforce declared demo permissions server-side.",
        "implementation": "1. Add lightweight server-side demo RBAC middleware/dependency (e.g., `X-Demo-Role` header mapped to signed/configured demo token or session cookie).\n2. Protect admin/debug endpoints (raw Cypher trace, config, prompt templates, eval triggers) behind `ADMIN` role.\n3. Document clearly that this is a *portfolio demo RBAC layer* (not production OIDC/SSO).",
        "acceptance": [
            "Server rejects unauthorized requests to admin-only endpoints with HTTP `403`.",
            "Doctor role receives sanitized clinical payloads without developer internals.",
        ],
        "tests": [
            "API tests verifying `403` for doctor role on admin routes and `200` for admin role.",
        ],
    },

    # --- Milestone 3: Architect-level evidence ---
    {
        "id": "TM-16",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P1 (High)",
        "title": "Publish system architecture documentation",
        "labels": ["architecture", "documentation", "portfolio"],
        "depends_on": ["TM-11"],
        "problem": "Architecture is summarized in `README.md`, but senior reviewers benefit from dedicated context, component, sequence, and data-flow documents under `docs/architecture/`.",
        "implementation": "1. Add `docs/architecture/system-overview.md`, `component-architecture.md`, `data-flow.md`, and clean SVG diagrams under `docs/architecture/diagrams/`.\n2. Cover request sequence for both Combined Path and Option-B Fallback Path.",
        "acceptance": [
            "A new engineer can understand all major components, data contracts, and runtime flows without reading the entire codebase.",
        ],
        "tests": [
            "Link check ensuring all image/document references resolve inside the repo.",
        ],
    },
    {
        "id": "TM-17",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P1 (High)",
        "title": "Document architecture decision records (ADRs)",
        "labels": ["architecture", "documentation", "portfolio"],
        "depends_on": ["TM-16"],
        "problem": "Key technology and design choices should be justified with explicit trade-offs, alternatives considered, and consequences rather than merely naming the stack.",
        "implementation": "1. Add `docs/decisions/ADR-001-hybrid-ai-architecture.md`.\n2. Add `ADR-002-graph-database.md` (Neo4j vs. relational SQL).\n3. Add `ADR-003-vector-retrieval.md` (Milvus Standalone embedded etcd vs. pgvector/FAISS).\n4. Add `ADR-004-evidence-reconciliation.md` (Option-B fallback & conflict handling).\n5. Add `ADR-005-dual-mode-sovereign-llm.md` (Cloud Bedrock vs. zero-egress local).",
        "acceptance": [
            "Each ADR documents Status, Context, Alternatives Considered, Decision, Trade-offs, and Consequences.",
        ],
        "tests": [
            "Manual review confirming no proprietary details are referenced.",
        ],
    },
    {
        "id": "TM-18",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P1 (High)",
        "title": "Document security and trust boundaries",
        "labels": ["security", "documentation", "architecture"],
        "depends_on": ["TM-06", "TM-12", "TM-15"],
        "problem": "Trust boundaries (patient isolation, untrusted clinical note text / prompt injection, model egress boundary, static demo vs. backend) should be formally threat-modeled referencing OWASP RAG Security and LLM01 guidance.",
        "implementation": "1. Add `docs/security/threat-model.md` and `docs/security/data-isolation.md`.\n2. Map each threat (cross-patient leakage, prompt injection via clinical notes, Cypher/Milvus filter injection, cloud egress violation) to concrete controls and test files.",
        "acceptance": [
            "Every identified threat maps to a specific code control and automated test (or documented out-of-scope enterprise gap).",
        ],
        "tests": [
            "Verify linked test paths exist in repository.",
        ],
    },
    {
        "id": "TM-19",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P2 (Medium)",
        "title": "Make local deployment reproducible",
        "labels": ["portfolio", "documentation"],
        "depends_on": ["TM-14"],
        "problem": "Verify clean-clone reproducibility of Docker Compose, `.env.example`, synthetic data & PDF generation, Neo4j/Milvus seeding, and test commands from a fresh shell.",
        "implementation": "1. Test clean setup flow end-to-end against Docker Compose.\n2. Pin exact dependency versions where needed (`requirements.txt`, Python 3.9+ / 3.11+ compatibility note).\n3. Add troubleshooting notes (port conflicts, container startup order, resetting volumes).",
        "acceptance": [
            "A reviewer can clone the repo, follow README steps verbatim, launch the app, and pass unit + integration tests.",
        ],
        "tests": [
            "Fresh-environment smoke checklist recorded in PR.",
        ],
    },
    {
        "id": "TM-20",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P1 (High)",
        "title": "Add continuous integration workflow",
        "labels": ["testing", "portfolio"],
        "depends_on": ["TM-01", "TM-09"],
        "problem": "Only the GitHub Pages deployment workflow exists today (`.github/workflows/deploy-pages.yml`). Pull requests and pushes should automatically run linting, unit tests, frontend typecheck/build, and evaluation checks.",
        "implementation": "1. Create `.github/workflows/ci.yml` running: `ruff check`, `pytest` (unit + conformance + security + evaluation), and `cd frontend && npm ci && npm run build`.\n2. Configure fail-fast clear reporting on PRs.",
        "acceptance": [
            "CI runs on push and pull_request to `main`.",
            "CI fails loudly when linting, tests, or frontend build fail.",
        ],
        "tests": [
            "Verified green workflow run on GitHub Actions.",
        ],
    },
    {
        "id": "TM-21",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P1 (High)",
        "title": "Clarify the public demo architecture",
        "labels": ["documentation", "portfolio"],
        "depends_on": [],
        "problem": "Visitors opening the public GitHub Pages deployment should immediately understand which parts replay pre-computed static JSON snapshots vs. what runs live when connected to Dockerized Neo4j + Milvus + FastAPI.",
        "implementation": "1. Add a subtle, non-intrusive *Static Cached Demo* banner/tooltip when `IS_GITHUB_PAGES` is true.\n2. Add a clear comparison table in `README.md` (Static GitHub Pages Mode vs. Local In-Memory Mode vs. Full Docker Neo4j+Milvus Mode).",
        "acceptance": [
            "Neither the README nor the public GitHub Pages UI implies live clinical matching is executing on GitHub Pages.",
            "Visitors know exactly what executes locally vs. statically.",
        ],
        "tests": [
            "Verify banner displays only in static demo mode (`IS_GITHUB_PAGES`) and not in live backend mode.",
        ],
    },
    {
        "id": "TM-22",
        "milestone": "M3",
        "phase": "Phase D — Demonstrate engineering maturity",
        "priority": "P2 (Medium)",
        "title": "Publish limitations and future architecture",
        "labels": ["architecture", "documentation", "portfolio"],
        "depends_on": ["TM-17", "TM-18"],
        "problem": "A senior/architect portfolio project should transparently describe what this demo intentionally omits and what an enterprise HIPAA/GDPR production deployment would require.",
        "implementation": "1. Add `docs/limitations.md` covering: clinical governance, FDA/MDR regulatory scope, enterprise IAM/SSO & audit logging (WORM), PHI de-identification, ontology normalization (UMLS/SNOMED/RxNorm services), model drift monitoring, and human-in-the-loop sign-off.",
        "acceptance": [
            "Production considerations are clearly articulated without claiming this portfolio demo implements or certifies them.",
            "Clearly distinguishes independent clean-room implementation from proprietary enterprise work.",
        ],
        "tests": [
            "README links clearly to `docs/limitations.md`.",
        ],
    },
]


def get_gcm_token() -> str:
    proc = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        text=True,
        capture_output=True,
        check=True,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("No GitHub token found in Git Credential Manager.")


def format_body(item: Dict[str, object]) -> str:
    deps = item["depends_on"]
    dep_text = ", ".join(str(d) for d in deps) if deps else "None"  # type: ignore[union-attr]
    acc_md = "\n".join(f"- [ ] {a}" for a in item["acceptance"])  # type: ignore[union-attr]
    test_md = "\n".join(f"- {t}" for t in item["tests"])  # type: ignore[union-attr]

    return f"""**ID:** `{item['id']}` · **Priority:** {item['priority']} · **Phase:** {item['phase']}
**Dependencies:** {dep_text}

### Problem
{item['problem']}

### Proposed Implementation
{item['implementation']}

### Acceptance Criteria
{acc_md}

### Test Cases
{test_md}
"""


def main() -> int:
    token = get_gcm_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "TrialMatch-Backlog-Creator",
    }

    with httpx.Client(headers=headers, timeout=20.0) as client:
        # 1. Create / update labels
        existing_labels = {l["name"] for l in client.get(f"{API_BASE}/labels?per_page=100").json()}
        for lbl in LABELS:
            if lbl["name"] in existing_labels:
                print(f"[LABEL] exists: {lbl['name']}")
            else:
                r = client.post(f"{API_BASE}/labels", json=lbl)
                r.raise_for_status()
                print(f"[LABEL] created: {lbl['name']}")

        # 2. Create / reuse milestones
        ms_map: Dict[str, int] = {}
        existing_ms = {
            m["title"]: m["number"]
            for m in client.get(f"{API_BASE}/milestones?state=all&per_page=50").json()
        }
        for ms in MILESTONES:
            if ms["title"] in existing_ms:
                ms_map[ms["key"]] = existing_ms[ms["title"]]
                print(f"[MILESTONE] exists: {ms['title']} (#{ms_map[ms['key']]})")
            else:
                r = client.post(
                    f"{API_BASE}/milestones",
                    json={"title": ms["title"], "description": ms["description"]},
                )
                r.raise_for_status()
                ms_map[ms["key"]] = r.json()["number"]
                print(f"[MILESTONE] created: {ms['title']} (#{ms_map[ms['key']]})")

        # 3. Create issues (idempotent by title prefix `[TM-XX]`)
        existing_issues = {
            iss["title"]: iss["number"]
            for iss in client.get(f"{API_BASE}/issues?state=all&per_page=100").json()
        }
        created = 0
        for item in ISSUES:
            full_title = f"[{item['id']}] {item['title']}"
            if full_title in existing_issues:
                print(f"[ISSUE] exists: #{existing_issues[full_title]} {full_title}")
                continue
            payload = {
                "title": full_title,
                "body": format_body(item),
                "labels": item["labels"],
                "milestone": ms_map[str(item["milestone"])],
            }
            r = client.post(f"{API_BASE}/issues", json=payload)
            r.raise_for_status()
            num = r.json()["number"]
            created += 1
            print(f"[ISSUE] created: #{num} {full_title}")

        print(f"\nDONE! Created {created} new issue(s). Total backlog: {len(ISSUES)}.")
    token = ""
    return 0


if __name__ == "__main__":
    sys.exit(main())
