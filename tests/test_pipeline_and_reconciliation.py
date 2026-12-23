"""Tests for Option-B fallback logic, Milvus patient isolation, and conflict detection."""

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.config import DeploymentMode, Settings
from core.models import CriterionStatus, ExecutionPath
from cypher_builder.compiler import CypherQueryBuilder
from ingestion.clinicaltrials_client import list_demo_trials
from llm_providers.mock import MockEmbeddingProvider, MockLLMProvider
from criteria_parser.criteria_parser import CriteriaParser
from rag_milvus.chunker import chunk_clinical_document
from rag_milvus.store import InMemoryVectorStore
from rag_milvus.verifier import UnstructuredRAGVerifier
from reconciliation.engine import HybridMatchingEngine
from reconciliation.neo4j_adapter import InMemoryGraphAdapter
from scripts.generate_synthetic_data import build_synthetic_dataset


def _make_engine(simulate_error: bool = False, simulate_zero: bool = False) -> HybridMatchingEngine:
    patients, documents = build_synthetic_dataset(seed=42)
    embedder = MockEmbeddingProvider(dimension=384)
    llm = MockLLMProvider()
    vec = InMemoryVectorStore(embedder=embedder)
    chunks = []
    for doc in documents:
        chunks.extend(chunk_clinical_document(doc))
    vec.upsert_chunks(chunks)

    graph = InMemoryGraphAdapter(
        patients=patients,
        simulate_combined_error=simulate_error,
        simulate_combined_zero_results=simulate_zero,
    )
    cfg = Settings(
        deployment_mode=DeploymentMode.SOVEREIGN,
        llm_provider="mock",
        embedding_provider="mock",
    )
    return HybridMatchingEngine(
        parser=CriteriaParser(llm_provider=llm),
        classifier=RuleBasedCriteriaClassifier(),
        cypher_builder=CypherQueryBuilder(),
        graph_adapter=graph,
        rag_verifier=UnstructuredRAGVerifier(vector_store=vec, llm_provider=llm, top_k=4),
        settings=cfg,
    )


def test_patient_scoped_rag_prevents_cross_patient_leakage():
    _, documents = build_synthetic_dataset(seed=42)
    vec = InMemoryVectorStore(embedder=MockEmbeddingProvider(dimension=128))
    for doc in documents:
        vec.upsert_chunks(chunk_clinical_document(doc))

    results = vec.search_patient_chunks("PT-1001", "decompensated heart failure", top_k=5)
    assert all(chunk.patient_id == "PT-1001" for chunk in results)


def test_combined_query_error_triggers_option_b_fallback():
    trial = [t for t in list_demo_trials() if t.nct_id == "NCT05123456"][0]
    engine = _make_engine(simulate_error=True)
    result = engine.run(trial)

    assert result.trace.execution_path == ExecutionPath.FALLBACK_PRESCREEN
    assert result.trace.combined_query_error is not None
    assert len(result.patients) > 0


def test_combined_zero_results_triggers_option_b_fallback_and_detects_conflicts():
    trial = [t for t in list_demo_trials() if t.nct_id == "NCT05123456"][0]
    engine = _make_engine(simulate_zero=True)
    result = engine.run(trial)

    assert result.trace.execution_path == ExecutionPath.FALLBACK_PRESCREEN
    conflict_patients = [p for p in result.patients if p.conflict_count > 0]
    # PT-1005 (HbA1c conflict) and PT-1010 (Heart Failure conflict) are in the T2DM cohort
    assert len(conflict_patients) >= 1
    assert any(
        cr.status == CriterionStatus.CONFLICT
        for p in conflict_patients
        for cr in p.criteria_results
    )


def test_structured_gap_fallback_resolves_missing_hba1c_via_rag():
    trial = [t for t in list_demo_trials() if t.nct_id == "NCT05123456"][0]
    engine = _make_engine(simulate_zero=True)
    result = engine.run(trial)

    pt_gap = [p for p in result.patients if p.patient_id == "PT-1006"][0]
    hba1c_res = [cr for cr in pt_gap.criteria_results if cr.entity == "HbA1c"][0]
    assert hba1c_res.structured_evidence is not None
    assert hba1c_res.structured_evidence.status == CriterionStatus.INSUFFICIENT_DATA
    assert hba1c_res.unstructured_evidence is not None
    assert hba1c_res.status == CriterionStatus.MATCH
