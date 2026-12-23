"""Unit tests for the deterministic JSON-to-NLP serializer."""

from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionType,
)
from nlp_serializer.serializer import serialize_criterion_to_nlp


def test_serialize_lab_lte():
    c = Criterion(
        criterion_id="INC-01",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.LAB,
        entity="HbA1c",
        operator=CriterionOperator.LTE,
        value=8.5,
        unit="%",
        raw_text="HbA1c <= 8.5%",
    )
    assert serialize_criterion_to_nlp(c) == "Patient has an HbA1c lab measurement less than or equal to 8.5%."


def test_serialize_lab_between_with_timeframe():
    c = Criterion(
        criterion_id="INC-02",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.LAB,
        entity="HbA1c",
        operator=CriterionOperator.BETWEEN,
        value=[7.5, 10.5],
        unit="%",
        timeframe="last 6 months",
        raw_text="HbA1c 7.5% to 10.5% within 6 months",
    )
    out = serialize_criterion_to_nlp(c)
    assert "between 7.5% and 10.5%" in out
    assert "last 6 months" in out


def test_serialize_imaging_and_assessment():
    ecog = Criterion(
        criterion_id="INC-03",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.CLINICAL_ASSESSMENT,
        entity="ECOG Performance Status",
        operator=CriterionOperator.BETWEEN,
        value=[0, 1],
        raw_text="ECOG 0-1",
    )
    assert "ECOG Performance Status between 0 and 1" in serialize_criterion_to_nlp(ecog)
