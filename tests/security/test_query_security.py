"""TM-06: Query security tests (Milvus filter injection, Cypher parameterization, path traversal)."""

import pytest

from core.security import (
    InvalidIdentifierError,
    build_milvus_patient_filter,
    validate_doc_id,
    validate_nct_id,
    validate_patient_id,
)
from llm_providers.mock import MockEmbeddingProvider
from rag_milvus.store import InMemoryVectorStore


@pytest.mark.parametrize(
    "malicious",
    [
        'PT-1" || patient_id != "',
        "PT-1' OR 1=1 --",
        "../../etc/passwd",
        "PT-1; DROP TABLE",
        "",
        "PT 1001",
    ],
)
def test_milvus_filter_rejects_injection_payloads(malicious):
    with pytest.raises(InvalidIdentifierError):
        build_milvus_patient_filter(malicious)

    vec = InMemoryVectorStore(embedder=MockEmbeddingProvider(dimension=64))
    with pytest.raises(InvalidIdentifierError):
        vec.search_patient_chunks(malicious, "heart failure")


def test_valid_milvus_filter_passes():
    assert build_milvus_patient_filter("PT-1001") == 'patient_id == "PT-1001"'


@pytest.mark.parametrize("bad_doc", ["../secret", "DOC-1/../../x", "DOC-1\\win", "BAD-1"])
def test_doc_id_rejects_path_traversal(bad_doc):
    with pytest.raises(InvalidIdentifierError):
        validate_doc_id(bad_doc)


def test_nct_id_validation():
    assert validate_nct_id("nct07158489") == "NCT07158489"
    with pytest.raises(InvalidIdentifierError):
        validate_nct_id("NCT123")


def test_cypher_builder_rejects_malicious_ids():
    from classifier.rule_classifier import RuleBasedCriteriaClassifier
    from core.models import Criterion, CriterionCategory, CriterionOperator, CriterionType
    from cypher_builder.compiler import CypherQueryBuilder

    builder = CypherQueryBuilder()
    clf = RuleBasedCriteriaClassifier()

    bad_crit = Criterion(
        criterion_id="INC-01' OR 1=1 //",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Type 2 Diabetes Mellitus",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="T2DM",
    )
    with pytest.raises(InvalidIdentifierError):
        builder.build_combined_query(clf.classify_all([bad_crit]))

    ok_crit = Criterion(
        criterion_id="INC-01",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Type 2 Diabetes Mellitus",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="T2DM",
    )
    cc = clf.classify(ok_crit)
    with pytest.raises(InvalidIdentifierError):
        builder.build_atomic_query(cc, ['PT-1" || true'])
    compiled = builder.build_atomic_query(cc, ["PT-1001"])
    assert "NOT coalesce(toLower(r.status), 'active') IN $inc_01_neg_statuses" in compiled.query
    assert "WITH p MATCH" not in compiled.query
