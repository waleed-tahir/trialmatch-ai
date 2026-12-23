"""FastAPI backend for TrialMatch Clinical patient shortlisting engine."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Iterator, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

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
    try:
        return _TRIAL_CLIENT.fetch_trial(nct_id, prefer_mock=prefer_mock)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/patients/{patient_id}/profile")
def get_patient_profile(patient_id: str) -> dict:
    """Return the full enriched FHIR-aligned synthetic EHR profile for a patient."""
    import json

    patients_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "patients.json"
    if patients_path.exists():
        patients = json.loads(patients_path.read_text(encoding="utf-8"))
    else:
        patients, _ = build_synthetic_dataset(seed=42)
    for p in patients:
        if p.get("patient_id") == patient_id:
            return p
    raise HTTPException(status_code=404, detail=f"Patient '{patient_id}' not found.")


@app.get("/api/documents/{doc_id}/pdf")
def get_document_pdf(doc_id: str) -> FileResponse:
    """Serve a generated synthetic clinical PDF report safely by document ID."""
    if not re.match(r"^DOC-[A-Z0-9-]+$", doc_id, flags=re.IGNORECASE):
        raise HTTPException(status_code=400, detail="Invalid document ID format.")
    pdf_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "pdfs" / f"{doc_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF report not found for {doc_id}.")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{doc_id}.pdf"'},
    )


@app.get("/api/documents/{doc_id}/content")
def get_document_content(doc_id: str) -> dict:
    """Return a synthetic clinical PDF as base64 inside JSON so download managers do not intercept inline viewing."""
    import base64

    if not re.match(r"^DOC-[A-Z0-9-]+$", doc_id, flags=re.IGNORECASE):
        raise HTTPException(status_code=400, detail="Invalid document ID format.")
    pdf_path = Path(__file__).resolve().parent.parent / "data" / "generated" / "pdfs" / f"{doc_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF report not found for {doc_id}.")
    raw_bytes = pdf_path.read_bytes()
    return {
        "doc_id": doc_id,
        "filename": f"{doc_id}.pdf",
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
