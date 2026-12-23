"""TM-01 & TM-02: Canonical operator semantics and temporal observation tests."""

from datetime import date

import pytest
from pydantic import ValidationError

from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionType,
)
from core.operators import (
    InvalidCriterionValueError,
    UnsupportedOperatorError,
    evaluate_scalar_operator,
    is_date_within_timeframe,
    parse_timeframe_days,
    select_temporal_observation,
    validate_operator_value,
)


@pytest.mark.parametrize(
    "actual,op,target,expected",
    [
        (8.0, "EQ", 8.0, True),
        (8.1, "EQ", 8.0, False),
        ("Female", "EQ", "female", True),
        (8.1, "NEQ", 8.0, True),
        (8.0, "NEQ", 8.0, False),
        (8.1, "GT", 8.0, True),
        (8.0, "GT", 8.0, False),
        (8.0, "GTE", 8.0, True),
        (7.9, "GTE", 8.0, False),
        (7.9, "LT", 8.0, True),
        (8.0, "LT", 8.0, False),
        (8.0, "LTE", 8.0, True),
        (8.1, "LTE", 8.0, False),
        (7.5, "BETWEEN", [7.5, 10.5], True),
        (10.5, "BETWEEN", [7.5, 10.5], True),
        (7.49, "BETWEEN", [7.5, 10.5], False),
        (10.51, "BETWEEN", [7.5, 10.5], False),
        ("Male", "IN", ["Male", "Female"], True),
        ("Other", "IN", ["Male", "Female"], False),
        (12, "IN", [10, 12, 14], True),
        (13, "IN", [10, 12, 14], False),
        ("present", "EXISTS", True, True),
        (None, "EXISTS", True, False),
        (None, "NOT_EXISTS", True, True),
        ("present", "NOT_EXISTS", True, False),
    ],
)
def test_canonical_operator_evaluation(actual, op, target, expected):
    assert evaluate_scalar_operator(actual, op, target) is expected


def test_unsupported_operator_fails_explicitly():
    with pytest.raises(UnsupportedOperatorError):
        validate_operator_value("APPROX_MATCH", 5)


@pytest.mark.parametrize(
    "op,value,timeframe",
    [
        ("GT", "not-a-number", None),
        ("LTE", None, None),
        ("BETWEEN", [10.0], None),
        ("BETWEEN", [10.0, 5.0], None),  # inverted bounds
        ("BETWEEN", ["a", "b"], None),
        ("IN", [], None),
        ("EQ", [1, 2], None),
        ("EQ", None, None),
        ("WITHIN_TIMEFRAME", True, None),
        ("WITHIN_TIMEFRAME", True, "sometime soon"),
        ("EXISTS", "bad", None),
    ],
)
def test_invalid_operator_values_rejected(op, value, timeframe):
    with pytest.raises(InvalidCriterionValueError):
        validate_operator_value(op, value, timeframe=timeframe)


def test_pydantic_criterion_rejects_inverted_between():
    with pytest.raises(ValidationError):
        Criterion(
            criterion_id="INC-01",
            type=CriterionType.INCLUSION,
            category=CriterionCategory.LAB,
            entity="HbA1c",
            operator=CriterionOperator.BETWEEN,
            value=[10.5, 7.5],
            unit="%",
            raw_text="HbA1c 10.5 to 7.5",
        )


def test_temporal_resolution_selects_latest_and_respects_timeframe():
    ref = date(2026, 12, 1)
    assert parse_timeframe_days("last 6 months") == 180
    assert parse_timeframe_days("within 12 weeks") == 84
    assert is_date_within_timeframe("2026-11-15", "last 30 days", reference_date=ref) is True
    assert is_date_within_timeframe("2026-10-01", "last 30 days", reference_date=ref) is False

    # Conflicting historical observations: old in-range vs. latest out-of-range
    obs = [
        {"date": "2026-02-01", "value": 8.0, "unit": "%"},
        {"date": "2026-11-20", "value": 11.4, "unit": "%"},
        {"date": "2026-06-15", "value": 8.5, "unit": "%"},
    ]
    selected, _ = select_temporal_observation(obs, reference_date=ref)
    assert selected is not None
    assert selected["value"] == 11.4
    assert selected["date"] == "2026-11-20"

    # Timeframe excludes all stale observations
    stale_only = [{"date": "2025-01-01", "value": 8.0, "unit": "%"}]
    sel_stale, note = select_temporal_observation(stale_only, timeframe="last 6 months", reference_date=ref)
    assert sel_stale is None
    assert "last 6 months" in note
