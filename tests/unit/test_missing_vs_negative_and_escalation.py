"""TM-03, TM-04 & TM-05: Missing vs negative evidence, patient-level RAG escalation, provenance."""

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.config import DeploymentMode, Settings
from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionStatus,
    CriterionType,
    EvidenceState,
    TrialMetadata,
)
from criteria_parser.criteria_parser import CriteriaParser
from cypher_builder.compiler import CypherQueryBuilder
from llm_providers.mock import MockEmbeddingProvider, MockLLMProvider
from rag_milvus.chunker import chunk_clinical_document
from rag_milvus.store import InMemoryVectorStore
from rag_milvus.verifier import UnstructuredRAGVerifier
from reconciliation.engine import HybridMatchingEngine
from reconciliation.neo4j_adapter import InMemoryGraphAdapter


def test_absent_condition_is_undocumented_not_negative():
    patients = [
        {"patient_id": "PT-A", "name": "Alice", "age": 55, "gender": "Female", "conditions": [], "medications": [], "labs": [], "procedures": []},
        {"patient_id": "PT-B", "name": "Bob", "age": 60, "gender": "Male", "conditions": [{"code": "I50", "name": "Heart Failure", "status": "ruled_out", "diagnosed_date": "2026-11-01"}], "medications": [], "labs": [], "procedures": []},
    ]
    adapter = InMemoryGraphAdapter(patients=patients)
    hf = Criterion(
        criterion_id="EXC-01",
        type=CriterionType.EXCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Heart Failure",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Heart Failure",
    )

    ev_a = adapter.evaluate_structured_criterion_detailed("PT-A", hf)
    assert ev_a.status == CriterionStatus.INSUFFICIENT_DATA
    assert ev_a.evidence_state == EvidenceState.ABSENT_UNDOCUMENTED

    ev_b = adapter.evaluate_structured_criterion_detailed("PT-B", hf)
    assert ev_b.status == CriterionStatus.NO_MATCH
    assert ev_b.evidence_state == EvidenceState.NEGATIVE


def test_patient_level_rag_escalation_runs_for_pt_b_even_when_pt_a_matches():
    patients = [
        {
            "patient_id": "PT-A",
            "name": "Alice",
            "age": 50,
            "gender": "Female",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "status": "active", "diagnosed_date": "2020-01-01"}],
            "medications": [],
            "labs": [{"code": "4548-4", "name": "HbA1c", "value": 8.2, "unit": "%", "date": "2026-11-15"}],
            "procedures": [],
        },
        {
            "patient_id": "PT-B",
            "name": "Bob",
            "age": 54,
            "gender": "Male",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "status": "active", "diagnosed_date": "2020-01-01"}],
            "medications": [],
            "labs": [],  # Missing HbA1c in structured graph!
            "procedures": [],
        },
    ]
    docs = [
        {
            "doc_id": "DOC-B-01",
            "patient_id": "PT-B",
            "doc_type": "lab_report",
            "doc_date": "2026-11-20",
            "text": "External lab report: HbA1c is 8.9% confirming uncontrolled hyperglycemia.",
        }
    ]

    vec = InMemoryVectorStore(embedder=MockEmbeddingProvider(dimension=128))
    for d in docs:
        vec.upsert_chunks(chunk_clinical_document(d))

    llm = MockLLMProvider()
    cfg = Settings(deployment_mode=DeploymentMode.SOVEREIGN, llm_provider="mock", embedding_provider="mock")
    engine = HybridMatchingEngine(
        parser=CriteriaParser(llm_provider=llm),
        classifier=RuleBasedCriteriaClassifier(),
        cypher_builder=CypherQueryBuilder(),
        graph_adapter=InMemoryGraphAdapter(patients=patients),
        rag_verifier=UnstructuredRAGVerifier(vector_store=vec, llm_provider=llm, top_k=2),
        settings=cfg,
    )
    trial = TrialMetadata(
        nct_id="NCT00000001",
        title="Escalation Test Trial",
        raw_eligibility_criteria="Inclusion Criteria:\n- Age 18 to 75 years\n- Type 2 Diabetes Mellitus\n- HbA1c 7.5% to 10.5%",
    )

    result = engine.run(trial, force_fallback=True)
    pt_b = [p for p in result.patients if p.patient_id == "PT-B"][0]
    hba1c_b = [c for c in pt_b.criteria_results if c.entity == "HbA1c"][0]

    assert hba1c_b.escalated is True
    assert hba1c_b.escalation_reason == "PATIENT_RECORD_MISSING"
    assert hba1c_b.status == CriterionStatus.MATCH
    # TM-05 provenance check
    assert hba1c_b.unstructured_evidence is not None
    assert len(hba1c_b.unstructured_evidence.provenance) >= 1
    assert hba1c_b.unstructured_evidence.provenance[0].source_id == "DOC-B-01"
    assert hba1c_b.unstructured_evidence.provenance[0].record_date == "2026-11-20"
