# TrialMatch Clinical

[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0088CA?style=flat-square&logo=github)](https://waleed-tahir.github.io/trialmatch-ai/)
[![Tests](https://img.shields.io/badge/Tests-81%20Unit%2FSec%2FEval%20%2B%201%20Docker%20E2E%20Passing-16A34A?style=flat-square)](#testing)
[![Stack](https://img.shields.io/badge/Stack-Neo4j%205.18%20%7C%20Milvus%202.4%20%7C%20FastAPI%20%7C%20React-334155?style=flat-square)](#architecture)

A clean-room, open-source **hybrid neuro-symbolic clinical trial patient matching engine** combining **Neo4j** structured knowledge graphs, **Milvus** patient-scoped RAG, deterministic schema classification, dual-mode **Cloud / Sovereign** LLM verification, and a **role-based clinical review UI**.

> **Clean-Room Portfolio Note:** Inspired by production clinical trial cohort-matching architecture developed over ~6 months in enterprise healthcare. This repository contains **100% synthetic patient records**, public/cached ClinicalTrials.gov protocols, **zero proprietary code, zero company branding, and zero real Protected Health Information (PHI)**.

---

## Live Interactive Demo & Media

- **Interactive Web App (GitHub Pages — runs offline via cached static snapshots):** [https://waleed-tahir.github.io/trialmatch-ai/](https://waleed-tahir.github.io/trialmatch-ai/)
- **Full Walkthrough Demo Video (`1600×900`, H.264 MP4, `2m 50s`):** [docs/demo/TrialMatch_Clinical_Demo.mp4](docs/demo/TrialMatch_Clinical_Demo.mp4)
- **Presentation Deck (PowerPoint, 14 slides):** [docs/TrialMatch_Clinical_Presentation.pptx](docs/TrialMatch_Clinical_Presentation.pptx)
- **Interactive HTML Slide Deck (14 slides, `←`/`→` keyboard nav):** [docs/TrialMatch_Clinical_Presentation.html](docs/TrialMatch_Clinical_Presentation.html)

| Streaming Interpret Overlay (`NCT07158489`) | Admin Pipeline Transparency & Conflict Queue |
| :---: | :---: |
| ![Streaming Interpret Overlay](docs/demo/screenshots/02_streaming_interpret_overlay.png) | ![Admin Pipeline Transparency](docs/demo/screenshots/11_admin_pipeline_overview.png) |

| Enriched FHIR-Aligned EHR Profile | Inline PDF Viewer (`pdfjs-dist` Canvas) |
| :---: | :---: |
| ![Enriched EHR Profile](docs/demo/screenshots/08_doctor_enriched_ehr_profile.png) | ![Inline PDF Viewer](docs/demo/screenshots/07_inline_pdf_viewer.png) |

---

## Key Capabilities

- **Real-World Trial Complexity (`NCT07158489`):** Showcases a real, recruiting Phase 2 NSCLC protocol from **ClinicalTrials.gov** with **56 parsed eligibility criteria statements** alongside `NCT05123456` (T2DM), `NCT06009876` (NSCLC), and `NCT04280705` (COVID-19).
- **Role-Based UI (Doctor vs. Admin/Developer):**
  - **Doctor View (`Dr. E. Vance`):** Zero technical jargon. Trials Directory → Live Streaming Interpret → 3-Layer Trial Interpretation & Editable Rules → Patient Cohort (`% Criteria Met`) → Patient Details with Enriched EHR Profile & inline `<canvas>` PDF Viewer.
  - **Admin / Developer View:** 6-card `Pipeline Transparency Bar`, JSON / Schema Router / Compiled Cypher / Programmatic NLP Inspector, side-by-side Neo4j vs. Milvus RAG + LLM Reconciliation, Docker Infrastructure Health, Framework-Agnostic Prompt Registry, and Evals & Logs.
- **Deterministic + LLM Hybrid Pipeline:** Strictly separates LLM criteria extraction (Pydantic-validated with error-feedback retries) from deterministic rule-based schema classification (`BASE_PRESCREEN`, `STRUCTURED`, `UNSTRUCTURED`).
- **Option-B Hybrid Fallback:** Primary combined parameterized Cypher query automatically falls back to relaxed base pre-screening + atomic `$patient_ids`-scoped Cypher queries + Milvus RAG escalation on error or zero-patient results.
- **Cross-Source Reconciliation & Conflict Detection:** Detects contradictions between structured Neo4j data and unstructured clinical notes/imaging (e.g., `PT-1005` HbA1c `8.2%` vs. `11.4%` lab report) and surfaces high-visibility amber `CONFLICT` callouts for physician review.
- **Sovereign Zero-Egress Mode:** `DEPLOYMENT_MODE=sovereign` enforces a hard runtime guard blocking outbound cloud LLM/embedding calls (`bedrock`, `cohere`).

---

## Architecture

![TrialMatch Clinical Architecture](docs/architecture.svg)

---

## Repository Layout

```text
trialmatch-ai/
├── .github/workflows/   # CI quality checks (ci.yml) + GitHub Pages deploy (deploy-pages.yml)
├── api/                 # FastAPI backend (/health, /trials, /interpret/stream, /match, /patients, /documents)
├── classifier/          # Declarative Neo4j Schema Registry + deterministic rule classifier
├── core/                # Pydantic v2 intermediate JSON models & sovereign-guarded config
├── criteria_parser/     # LLM criteria parser with validation error-feedback retries
├── cypher_builder/      # Parameterized Cypher compiler (combined, pre-screen, atomic)
├── docs/                # Demo MP4 video, PPTX & interactive HTML decks, UI keyframes
├── frontend/            # Role-based React + TypeScript + Tailwind UI + static demo-data cache
├── ingestion/           # ClinicalTrials.gov API v2 client + 4 demo trials (incl. NCT07158489)
├── llm_providers/       # Cloud (AWS Bedrock, Cohere) + Sovereign (Ollama, vLLM, Local, Mock)
├── nlp_serializer/      # Deterministic JSON-to-NLP serializer
├── prompts/             # Versioned YAML/Jinja2 templates + PromptAdapter registry
├── rag_milvus/          # Milvus Standalone wrapper (strict patient_id filter) + chunker
├── reconciliation/      # Option-B hybrid executor & cross-source conflict reconciliation
├── scripts/             # Synthetic data, PDF generator, Neo4j/Milvus setup, demo & deck builders
├── tests/               # 15 unit tests + 1 Docker E2E integration test
├── docker-compose.yml   # Neo4j 5.18 (APOC) + Milvus Standalone 2.4.15 (embedded etcd + local)
├── embedEtcd.yaml       # Single-container embedded etcd config for Milvus Standalone
└── Makefile             # Turnkey developer commands
```

---

## Architecture & Engineering Documentation

- **System Overview:** [docs/architecture/system-overview.md](docs/architecture/system-overview.md) · [Component Architecture](docs/architecture/component-architecture.md) · [Data Flow](docs/architecture/data-flow.md)
- **Architecture Decision Records (ADRs):**
  [ADR-001 Hybrid AI](docs/decisions/ADR-001-hybrid-ai-architecture.md) · [ADR-002 Neo4j](docs/decisions/ADR-002-graph-database.md) · [ADR-003 Milvus](docs/decisions/ADR-003-vector-retrieval.md) · [ADR-004 Reconciliation](docs/decisions/ADR-004-evidence-reconciliation.md) · [ADR-005 Sovereign LLM](docs/decisions/ADR-005-dual-mode-sovereign-llm.md)
- **Evaluation & Benchmarks:** [Dataset Description](docs/evaluation/dataset-description.md) · [Methodology & Confidence Note](docs/evaluation/methodology.md) · [Benchmark Results (`accuracy=87.5%`, `macro_f1=0.858`)](docs/evaluation/benchmark-results.md)
- **Security & Trust Boundaries:** [Threat Model](docs/security/threat-model.md) · [Patient Data Isolation](docs/security/data-isolation.md)
- **Limitations & Enterprise Roadmap:** [docs/limitations.md](docs/limitations.md)

## Public Demo vs. Live Local Execution

| Mode | What Runs Live | What Uses Cached Snapshots |
| --- | --- | --- |
| **GitHub Pages (`IS_GITHUB_PAGES`)** | Full React UI, criteria editing, filtering, CSV export, inline `<canvas>` PDF rendering | Trial metadata, matching results, EHR profiles, base64 PDFs (`frontend/public/demo-data/`). **No live Neo4j, Milvus, or LLM executes on GitHub Pages.** |
| **Local In-Memory (`DATA_BACKEND=memory`)** | FastAPI backend, real criteria parsing/classification, Option-B fallback, quote verification, demo RBAC | In-memory graph & vector store (zero Docker required). |
| **Full Docker Stack (`DATA_BACKEND=docker`)** | Everything above **plus** live **Neo4j 5.18 (APOC)** Cypher queries and **Milvus Standalone 2.4.15** HNSW vector search | Local/mock or configured Cloud/Sovereign LLM provider. |

## Quickstart

### 1. Full Docker Stack (Neo4j 5.18 + Milvus Standalone 2.4.15)

```bash
cp .env.example .env
# Set DATA_BACKEND=docker in .env
docker compose up -d

pip install -r requirements.txt
pip install fpdf2  # optional, for generating synthetic clinical PDFs

python scripts/generate_synthetic_data.py
python scripts/generate_clinical_pdfs.py
python scripts/setup_neo4j.py
python scripts/setup_milvus.py

# Launch FastAPI backend (port 8000) & React UI (port 5173)
uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
cd frontend && npm install && npm run dev
```

### 2. Zero-Infra Local Mode (`DATA_BACKEND=memory`)

Leave `DATA_BACKEND=memory` in `.env` and run `uvicorn api.main:app --reload` + `cd frontend && npm run dev` to run the entire pipeline in memory without Docker.

### 3. Regenerate Static GitHub Pages Snapshots

```bash
python scripts/export_static_demo.py
cd frontend && npm run build
```

---

## Testing

```bash
# Run 81 unit, security, conformance & evaluation tests (no Docker required)
pytest

# Run end-to-end Docker integration test against live Neo4j + Milvus
pytest -m integration
```

---

## Environment Variables (Cloud vs. Sovereign Mode)

| Variable | Cloud Mode (AWS Bedrock) | Sovereign / Zero-Egress Mode |
| --- | --- | --- |
| `DEPLOYMENT_MODE` | `cloud` | `sovereign` *(blocks all cloud calls)* |
| `LLM_PROVIDER` | `bedrock` or `cohere` | `ollama`, `openai_compatible_local`, or `mock` |
| `EMBEDDING_PROVIDER` | `bedrock` or `cohere` | `sentence_transformers`, `ollama`, or `mock` |
| `AWS_REGION` | `us-east-1` | *(unused)* |
| `BEDROCK_LLM_MODEL_ID` | `anthropic.claude-3-5-sonnet-20240620-v1:0` | *(unused)* |
| `OLLAMA_BASE_URL` | *(unused)* | `http://localhost:11434` |
| `OLLAMA_LLM_MODEL` | *(unused)* | `llama3.1:8b` |
| `SENTENCE_TRANSFORMERS_MODEL` | *(unused)* | `BAAI/bge-small-en-v1.5` |
| `DATA_BACKEND` | `docker` or `memory` | `docker` or `memory` |

---

## Adding Custom Framework-Specific Prompt Adapters

Core prompts live as plain versioned YAML/Jinja2 templates under `prompts/default/`. Swap in LangChain, LangGraph, DSPy, or LlamaIndex without modifying pipeline logic:

```python
from prompts.registry import RenderedPrompt, register_prompt_adapter

class MyDSPyPromptAdapter:
    adapter_name = "dspy"

    def render(self, prompt_name: str, variables: dict) -> RenderedPrompt:
        ...

register_prompt_adapter("dspy", MyDSPyPromptAdapter)
```

Set `PROMPT_ADAPTER=dspy` in `.env`. An example `LangChainPromptAdapter` is included in `prompts/adapters/langchain_adapter.py`.
