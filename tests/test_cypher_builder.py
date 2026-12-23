"""Unit tests for parameterized Cypher query compilation."""

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionType,
)
from cypher_builder.compiler import CypherQueryBuilder


def _sample_classified():
    clf = RuleBasedCriteriaClassifier()
    raw = [
        Criterion(
            criterion_id="INC-01",
            type=CriterionType.INCLUSION,
            category=CriterionCategory.DEMOGRAPHICS,
            entity="Age",
            operator=CriterionOperator.BETWEEN,
            value=[18, 75],
            unit="years",
            raw_text="Age 18 to 75 years",
        ),
        Criterion(
            criterion_id="INC-02",
            type=CriterionType.INCLUSION,
            category=CriterionCategory.CONDITION,
            entity="Type 2 Diabetes Mellitus",
            operator=CriterionOperator.EXISTS,
            value=True,
            raw_text="Type 2 Diabetes Mellitus",
        ),
        Criterion(
            criterion_id="INC-03",
            type=CriterionType.INCLUSION,
            category=CriterionCategory.LAB,
            entity="HbA1c",
            operator=CriterionOperator.GTE,
            value=7.5,
            unit="%",
            raw_text="HbA1c >= 7.5%",
        ),
        Criterion(
            criterion_id="EXC-01",
            type=CriterionType.EXCLUSION,
            category=CriterionCategory.CONDITION,
            entity="Pregnancy",
            operator=CriterionOperator.EXISTS,
            value=True,
            raw_text="Pregnancy",
        ),
    ]
    return clf.classify_all(raw)


def test_combined_query_is_parameterized():
    builder = CypherQueryBuilder()
    compiled = builder.build_combined_query(_sample_classified())
    assert "MATCH (p:Patient)" in compiled.query
    assert "$inc_01_min" in compiled.query
    assert "$inc_02_code" in compiled.query
    assert compiled.params["inc_02_code"] == "E11"
    assert "NOT EXISTS" in compiled.query
    assert compiled.params["exc_01_code"] == "Z33.1"


def test_atomic_query_scopes_to_patient_ids():
    builder = CypherQueryBuilder()
    classified = _sample_classified()
    hba1c = [c for c in classified if c.criterion.criterion_id == "INC-03"][0]
    atomic = builder.build_atomic_query(hba1c, ["PT-1001", "PT-1002"])
    assert "p.patient_id IN $patient_ids" in atomic.query
    assert atomic.params["patient_ids"] == ["PT-1001", "PT-1002"]
    assert atomic.params["inc_03_lab"] == "HbA1c"
