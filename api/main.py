"""FastAPI backend for TrialMatch Clinical patient shortlisting engine."""

from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path
from typing import Iterator, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from core.security import InvalidIdentifierError, validate_doc_id, validate_nct_id, validate_patient_id

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.config import get_settings
from core.models import PipelineResult, TrialMetadata
from cypher_builder.compiler import CypherQueryBuilder
from ingestion.clinicaltrials_client import ClinicalTrialsClient, list_demo_trials
from llm_providers.factory import get_embedding_provider, get_llm_provider
from criteria_parser.criteria_parser import CriteriaParser
from prompts.registry import get_prompt_adapter
from rag_milvus.chunker import chunk_clinical_document
from rag_milvus.store import ClinicalVectorStore, InMemoryVectorStore, MilvusVectorStore
from rag_milvus.verifier import UnstructuredRAGVerifier
from reconciliation.engine import HybridMatchingEngine
from reconciliation.neo4j_adapter import GraphAdapter, InMemoryGraphAdapter, Neo4jGraphAdapter
from scripts.generate_synthetic_data import build_synthetic_dataset

settings = get_settings()

app = FastAPI(
    title="TrialMatch Clinical API",
    description="Clean-room hybrid neuro-symbolic clinical trial patient matching engine.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MatchRequest(BaseModel):
    nct_id: str = Field(..., examples=["NCT05123456"])
    prefer_mock_trial: bool = True
    force_fallback: bool = False


def _build_engine() -> HybridMatchingEngine:
    llm = get_llm_provider(settings)
    embedder = get_embedding_provider(settings)
    prompt_adapter = get_prompt_adapter(settings.prompt_adapter)

    if settings.data_backend == "docker":
        graph: GraphAdapter = Neo4jGraphAdapter(settings=settings)
        vector_store: ClinicalVectorStore = MilvusVectorStore(embedder=embedder, settings=settings)
    else:
        patients, documents = build_synthetic_dataset(seed=42)
        graph = InMemoryGraphAdapter(patients=patients)
        mem_store = InMemoryVectorStore(embedder=embedder)
        all_chunks = []
        for doc in documents:
            all_chunks.extend(chunk_clinical_document(doc))
        mem_store.upsert_chunks(all_chunks)
        vector_store = mem_store

    return HybridMatchingEngine(
        parser=CriteriaParser(llm_provider=llm, prompt_adapter=prompt_adapter),
        classifier=RuleBasedCriteriaClassifier(),
        cypher_builder=CypherQueryBuilder(),
        graph_adapter=graph,
        rag_verifier=UnstructuredRAGVerifier(
            vector_store=vector_store,
            llm_provider=llm,
            prompt_adapter=prompt_adapter,
            top_k=settings.milvus_top_k,
        ),
        settings=settings,
    )


_ENGINE: Optional[HybridMatchingEngine] = None
_TRIAL_CLIENT = ClinicalTrialsClient(settings=settings)


def get_engine() -> HybridMatchingEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = _build_engine()
    return _ENGINE


class ErrorEnvelope(BaseModel):
    error_code: str
    message: str
    detail: Optional[str] = None
    request_id: str


def _error_response(status_code: int, code: str, message: str, detail: Optional[str] = None) -> JSONResponse:
    rid = str(uuid.uuid4())[:8]
    return JSONResponse(
        status_code=status_code,
        content=ErrorEnvelope(error_code=code, message=message, detail=detail, request_id=rid).model_dump(),
    )


@app.exception_handler(HTTPException)
async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
    return _error_response(exc.status_code, f"HTTP_{exc.status_code}", str(exc.detail))


@app.exception_handler(InvalidIdentifierError)
async def handle_invalid_id(_: Request, exc: InvalidIdentifierError) -> JSONResponse:
    return _error_response(400, "INVALID_IDENTIFIER", str(exc))


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    return _error_response(422, "VALIDATION_ERROR", "Invalid request payload.", str(exc))


def require_admin_role(x_demo_role: str = Header(default="doctor", alias="X-Demo-Role")) -> str:
    """Portfolio demo server-side RBAC guard (TM-15 — NOT production OIDC/SSO)."""
    role = x_demo_role.strip().lower()
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin role required (set header X-Demo-Role: admin). Portfolio demo RBAC enforced server-side.",
        )
    return role


@app.get("/api/health/live")
def health_live() -> dict:
    """Process liveness probe (TM-14)."""
    return {"status": "alive"}


@app.get("/api/health/ready")
def health_ready() -> JSONResponse:
    """Dependency readiness probe verifying Neo4j/Milvus when DATA_BACKEND=docker (TM-14)."""
    checks = {"data_backend": settings.data_backend, "neo4j": "not_required", "milvus": "not_required"}
    if settings.data_backend == "docker":
        try:
            adapter = Neo4jGraphAdapter(settings=settings)
            adapter.get_patient_profiles(["PT-1001"])
            adapter.close()
            checks["neo4j"] = "ready"
        except Exception as exc:
            checks["neo4j"] = f"error: {exc}"
            return _error_response(503, "DEPENDENCY_UNAVAILABLE", "Neo4j is not ready.", str(exc))
        try:
            from pymilvus import connections, utility  # type: ignore

            connections.connect(alias="ready_check", host=settings.milvus_host, port=str(settings.milvus_port))
            _ = utility.list_collections(using="ready_check")
            connections.disconnect("ready_check")
            checks["milvus"] = "ready"
        except Exception as exc:
            checks["milvus"] = f"error: {exc}"
            return _error_response(503, "DEPENDENCY_UNAVAILABLE", "Milvus is not ready.", str(exc))
    return JSONResponse(status_code=200, content={"status": "ready", "checks": checks})


@app.get("/api/admin/config")
def get_admin_config(_: str = Depends(require_admin_role)) -> dict:
    """Protected admin-only runtime configuration summary (TM-15)."""
    return {
        "deployment_mode": settings.deployment_mode.value,
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "data_backend": settings.data_backend,
        "prompt_adapter": settings.prompt_adapter,
        "milvus_collection": settings.milvus_collection,
        "milvus_top_k": settings.milvus_top_k,
        "rbac_note": "Portfolio demo server-side RBAC via X-Demo-Role header (not production OIDC/SSO).",
    }


@app.get("/api/admin/evaluations")
def get_admin_evaluations(_: str = Depends(require_admin_role)) -> dict:
    """Protected admin-only computed benchmark evaluation results (TM-09, TM-15)."""
    eval_path = Path(__file__).resolve().parent.parent / "frontend" / "public" / "demo-data" / "eval_results.json"
    if not eval_path.exists():
        raise HTTPException(status_code=404, detail="Evaluation results not found. Run scripts/run_evaluation.py.")
    return json.loads(eval_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "deployment_mode": settings.deployment_mode.value,
        "mode_label": settings.mode_label,
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "data_backend": settings.data_backend,
        "prompt_adapter": settings.prompt_adapter,
    }


@app.get("/api/trials/demo", response_model=List[TrialMetadata])
def get_demo_trials() -> List[TrialMetadata]:
    return list_demo_trials()


@app.get("/api/trials/{nct_id}", response_model=TrialMetadata)
def get_trial(nct_id: str, prefer_mock: bool = False) -> TrialMetadata:
    safe_nct = validate_nct_id(nct_id)
    try:
        return _TRIAL_CLIENT.fetch_trial(safe_nct, prefer_mock=prefer_mock)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/patients/{patient_id}/profile")
def get_patient_profile(patient_id: str) -> dict:
    """Return the full enriched FHIR-aligned synthetic EHR profile for a patient."""
    safe_pid = validate_patient_id(patient_id)
    patients_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "patients.json"
    if patients_path.exists():
        patients = json.loads(patients_path.read_text(encoding="utf-8"))
    else:
        patients, _ = build_synthetic_dataset(seed=42)
    for p in patients:
        if p.get("patient_id") == safe_pid:
            return p
    raise HTTPException(status_code=404, detail=f"Patient '{safe_pid}' not found.")


@app.get("/api/documents/{doc_id}/pdf")
def get_document_pdf(doc_id: str) -> FileResponse:
    """Serve a generated synthetic clinical PDF report safely by document ID."""
    safe_doc = validate_doc_id(doc_id)
    pdf_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "pdfs" / f"{safe_doc}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF report not found for {safe_doc}.")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{safe_doc}.pdf"'},
    )


@app.get("/api/documents/{doc_id}/content")
def get_document_content(doc_id: str) -> dict:
    """Return a synthetic clinical PDF as base64 inside JSON so download managers do not intercept inline viewing."""
    import base64

    safe_doc = validate_doc_id(doc_id)
    pdf_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "pdfs" / f"{safe_doc}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF report not found for {safe_doc}.")
    raw_bytes = pdf_path.read_bytes()
    return {
        "doc_id": safe_doc,
        "filename": f"{safe_doc}.pdf",
        "size_bytes": len(raw_bytes),
        "pdf_base64": base64.b64encode(raw_bytes).decode("ascii"),
    }


@app.get("/api/trials/{nct_id}/interpret/stream")
def stream_trial_interpretation(nct_id: str, prefer_mock: bool = True) -> StreamingResponse:
    """Stream Server-Sent Events showing live parsing and classification of each criterion."""
    from nlp_serializer.serializer import serialize_criterion_to_nlp

    try:
        trial = _TRIAL_CLIENT.fetch_trial(nct_id, prefer_mock=prefer_mock)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    def event_generator() -> Iterator[str]:
        def sse(event: str, data: dict) -> str:
            return f"event: {event}\ndata: {json.dumps(data)}\n\n"

        yield sse("stage", {
            "step": "fetch",
            "message": f"Loaded protocol {trial.nct_id} ({len(trial.raw_eligibility_criteria)} chars)",
            "nct_id": trial.nct_id,
            "title": trial.title,
        })
        time.sleep(0.08)

        llm = get_llm_provider(settings)
        prompt_adapter = get_prompt_adapter(settings.prompt_adapter)
        parser = CriteriaParser(llm_provider=llm, prompt_adapter=prompt_adapter)
        clf = RuleBasedCriteriaClassifier()

        yield sse("stage", {
            "step": "parse",
            "message": "Extracting inclusion and exclusion statements...",
        })
        parsed = parser.parse(trial.nct_id, trial.raw_eligibility_criteria)
        total = len(parsed.criteria)

        yield sse("stage", {
            "step": "classify",
            "message": f"Classifying {total} extracted statements against record schema...",
            "total": total,
        })

        classified = []
        for idx, crit in enumerate(parsed.criteria, start=1):
            cc = clf.classify(crit)
            cc.serialized_nlp = serialize_criterion_to_nlp(crit)
            classified.append(cc)
            yield sse("criterion", {
                "index": idx,
                "total": total,
                "criterion_id": crit.criterion_id,
                "type": crit.type.value,
                "category": crit.category.value,
                "entity": crit.entity,
                "routing_tag": cc.routing_tag.value,
                "raw_text": crit.raw_text,
            })
            # Gentle pacing for crisp visual streaming without slowing large trials down
            time.sleep(0.025 if total > 20 else 0.06)

        yield sse("complete", {
            "total": total,
            "inclusion_count": sum(1 for c in classified if c.criterion.type.value == "INCLUSION"),
            "exclusion_count": sum(1 for c in classified if c.criterion.type.value == "EXCLUSION"),
            "base_prescreen": sum(1 for c in classified if c.routing_tag.value == "BASE_PRESCREEN"),
            "structured": sum(1 for c in classified if c.routing_tag.value == "STRUCTURED"),
            "unstructured": sum(1 for c in classified if c.routing_tag.value == "UNSTRUCTURED"),
        })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/match", response_model=PipelineResult)
def run_matching(req: MatchRequest) -> PipelineResult:
    try:
        trial = _TRIAL_CLIENT.fetch_trial(req.nct_id, prefer_mock=req.prefer_mock_trial)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    engine = get_engine()
    return engine.run(trial=trial, force_fallback=req.force_fallback)
