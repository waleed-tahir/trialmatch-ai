"""Unit tests for the deterministic Stage 3 rule-based schema classifier."""

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionType,
    RoutingTag,
)


def test_classifies_demographics_and_primary_condition_as_base_prescreen():
    clf = RuleBasedCriteriaClassifier()

    age = Criterion(
        criterion_id="INC-01",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.DEMOGRAPHICS,
        entity="Age",
        operator=CriterionOperator.BETWEEN,
        value=[18, 75],
        unit="years",
        raw_text="Age 18 to 75 years",
    )
    t2dm = Criterion(
        criterion_id="INC-02",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Type 2 Diabetes Mellitus",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Confirmed Type 2 Diabetes Mellitus",
    )
    metformin = Criterion(
        criterion_id="INC-03",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.MEDICATION,
        entity="Metformin",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Current therapy with Metformin",
    )

    assert clf.classify(age).routing_tag == RoutingTag.BASE_PRESCREEN
    assert clf.classify(t2dm).routing_tag == RoutingTag.BASE_PRESCREEN
    assert clf.classify(metformin).routing_tag == RoutingTag.BASE_PRESCREEN


def test_classifies_registered_lab_and_exclusion_condition_as_structured():
    clf = RuleBasedCriteriaClassifier()

    hba1c = Criterion(
        criterion_id="INC-04",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.LAB,
        entity="HbA1c",
        operator=CriterionOperator.BETWEEN,
        value=[7.5, 10.5],
        unit="%",
        raw_text="HbA1c 7.5% to 10.5%",
    )
    pregnancy = Criterion(
        criterion_id="EXC-01",
        type=CriterionType.EXCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Pregnancy",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Pregnancy",
    )

    assert clf.classify(hba1c).routing_tag == RoutingTag.STRUCTURED
    assert clf.classify(pregnancy).routing_tag == RoutingTag.STRUCTURED


def test_classifies_imaging_ecog_and_unregistered_entities_as_unstructured():
    clf = RuleBasedCriteriaClassifier()

    ecog = Criterion(
        criterion_id="INC-05",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.CLINICAL_ASSESSMENT,
        entity="ECOG Performance Status",
        operator=CriterionOperator.BETWEEN,
        value=[0, 1],
        raw_text="ECOG performance status 0 to 1",
    )
    ct = Criterion(
        criterion_id="INC-06",
        type=CriterionType.INCLUSION,
        category=CriterionCategory.IMAGING,
        entity="Measurable Target Lesion on CT",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Measurable target lesion on chest CT scan",
    )
    nyha = Criterion(
        criterion_id="EXC-02",
        type=CriterionType.EXCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Heart Failure",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Active or decompensated Heart Failure (NYHA Class III or IV)",
    )
    unknown = Criterion(
        criterion_id="EXC-03",
        type=CriterionType.EXCLUSION,
        category=CriterionCategory.CONDITION,
        entity="Rare Unregistered Syndrome XYZ",
        operator=CriterionOperator.EXISTS,
        value=True,
        raw_text="Rare Unregistered Syndrome XYZ",
    )

    assert clf.classify(ecog).routing_tag == RoutingTag.UNSTRUCTURED
    assert clf.classify(ct).routing_tag == RoutingTag.UNSTRUCTURED
    assert clf.classify(nyha).routing_tag == RoutingTag.UNSTRUCTURED
    assert clf.classify(unknown).routing_tag == RoutingTag.UNSTRUCTURED
