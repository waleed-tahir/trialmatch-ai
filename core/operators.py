"""Canonical criterion operator semantics and temporal parsing (TM-01, TM-02).

Single source of truth shared by Pydantic validation, `CypherQueryBuilder`, and
`InMemoryGraphAdapter` so every advertised operator behaves identically.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from enum import Enum
from typing import Any, List, Optional, Tuple


class UnsupportedOperatorError(ValueError):
    """Raised when an unknown or unsupported criterion operator is encountered."""


class InvalidCriterionValueError(ValueError):
    """Raised when a criterion value does not match its operator's contract."""


class TemporalPolicy(str, Enum):
    LATEST = "LATEST"
    ANY_IN_TIMEFRAME = "ANY_IN_TIMEFRAME"


SUPPORTED_OPERATORS = frozenset(
    {
        "EQ",
        "NEQ",
        "GT",
        "GTE",
        "LT",
        "LTE",
        "BETWEEN",
        "EXISTS",
        "NOT_EXISTS",
        "IN",
        "WITHIN_TIMEFRAME",
    }
)

RELATIONAL_NUMERIC_OPERATORS = frozenset({"GT", "GTE", "LT", "LTE"})


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_operator_value(
    operator: Any,
    value: Any,
    timeframe: Optional[str] = None,
) -> None:
    """Strictly validate `(operator, value, timeframe)` combinations.

    Raises `UnsupportedOperatorError` or `InvalidCriterionValueError`.
    """
    op_str = operator.value if hasattr(operator, "value") else str(operator)
    if op_str not in SUPPORTED_OPERATORS:
        raise UnsupportedOperatorError(
            f"Unsupported criterion operator '{op_str}'. "
            f"Supported: {sorted(SUPPORTED_OPERATORS)}."
        )

    if op_str in RELATIONAL_NUMERIC_OPERATORS:
        if not _is_number(value):
            raise InvalidCriterionValueError(
                f"Operator '{op_str}' requires a numeric scalar value; got {type(value).__name__} ({value!r})."
            )
        return

    if op_str == "BETWEEN":
        if not isinstance(value, list) or len(value) != 2:
            raise InvalidCriterionValueError(
                "Operator 'BETWEEN' requires a 2-element numeric list [min, max]."
            )
        lo, hi = value
        if not (_is_number(lo) and _is_number(hi)):
            raise InvalidCriterionValueError(
                f"Operator 'BETWEEN' bounds must be numeric; got {value!r}."
            )
        if float(lo) > float(hi):
            raise InvalidCriterionValueError(
                f"Operator 'BETWEEN' requires min <= max; got [{lo}, {hi}]."
            )
        return

    if op_str == "IN":
        if not isinstance(value, list) or len(value) == 0:
            raise InvalidCriterionValueError(
                "Operator 'IN' requires a non-empty list of allowed values."
            )
        return

    if op_str in {"EQ", "NEQ"}:
        if value is None or isinstance(value, list):
            raise InvalidCriterionValueError(
                f"Operator '{op_str}' requires a non-null scalar value; got {value!r}."
            )
        return

    if op_str == "WITHIN_TIMEFRAME":
        if not timeframe or not str(timeframe).strip():
            raise InvalidCriterionValueError(
                "Operator 'WITHIN_TIMEFRAME' requires a non-empty timeframe string (e.g., 'last 6 months')."
            )
        parse_timeframe_days(timeframe)
        return

    # EXISTS / NOT_EXISTS accept None or bool cleanly
    if op_str in {"EXISTS", "NOT_EXISTS"}:
        if value is not None and not isinstance(value, bool):
            raise InvalidCriterionValueError(
                f"Operator '{op_str}' accepts only null or boolean values; got {value!r}."
            )


def parse_timeframe_days(timeframe: Optional[str]) -> int:
    """Convert natural timeframe strings into an exact integer day count.

    Examples: 'last 6 months' -> 180, 'within 12 weeks' -> 84, 'past 30 days' -> 30, '1 year' -> 365.
    """
    if not timeframe:
        raise InvalidCriterionValueError("Timeframe cannot be empty.")
    low = timeframe.strip().lower()
    m = re.search(r"(\d+)\s*(day|days|week|weeks|month|months|year|years)", low)
    if not m:
        raise InvalidCriterionValueError(
            f"Cannot parse timeframe '{timeframe}'. Expected e.g. 'last 6 months', 'within 12 weeks', '30 days'."
        )
    amount = int(m.group(1))
    if amount <= 0:
        raise InvalidCriterionValueError(f"Timeframe amount must be positive; got '{timeframe}'.")
    unit = m.group(2)
    if unit.startswith("day"):
        return amount
    if unit.startswith("week"):
        return amount * 7
    if unit.startswith("month"):
        return amount * 30
    return amount * 365


def is_date_within_timeframe(
    record_date_str: Optional[str],
    timeframe: str,
    reference_date: Optional[date] = None,
) -> bool:
    """Return True iff `record_date_str` (YYYY-MM-DD) falls within `[ref - days, ref]`."""
    if not record_date_str:
        return False
    try:
        rec = date.fromisoformat(record_date_str[:10])
    except ValueError:
        return False
    ref = reference_date or date.today()
    days = parse_timeframe_days(timeframe)
    cutoff = ref - timedelta(days=days)
    return cutoff <= rec <= ref


def evaluate_scalar_operator(
    actual: Any,
    operator: Any,
    target: Any,
    *,
    record_date: Optional[str] = None,
    timeframe: Optional[str] = None,
    reference_date: Optional[date] = None,
) -> bool:
    """Evaluate a scalar observation against a validated canonical operator."""
    op_str = operator.value if hasattr(operator, "value") else str(operator)
    validate_operator_value(op_str, target, timeframe=timeframe)

    if op_str == "EXISTS":
        return actual is not None
    if op_str == "NOT_EXISTS":
        return actual is None
    if op_str == "WITHIN_TIMEFRAME":
        return actual is not None and is_date_within_timeframe(
            record_date, str(timeframe), reference_date=reference_date
        )

    if actual is None:
        return False

    if op_str == "BETWEEN":
        if not _is_number(actual):
            return False
        lo, hi = float(target[0]), float(target[1])
        return lo <= float(actual) <= hi

    if op_str == "IN":
        if _is_number(actual):
            return any(_is_number(item) and float(actual) == float(item) for item in target)
        return str(actual).strip().lower() in {str(item).strip().lower() for item in target}

    if op_str == "EQ":
        if _is_number(actual) and _is_number(target):
            return float(actual) == float(target)
        return str(actual).strip().lower() == str(target).strip().lower()

    if op_str == "NEQ":
        if _is_number(actual) and _is_number(target):
            return float(actual) != float(target)
        return str(actual).strip().lower() != str(target).strip().lower()

    if op_str in RELATIONAL_NUMERIC_OPERATORS:
        if not _is_number(actual):
            return False
        av, tv = float(actual), float(target)
        if op_str == "GT":
            return av > tv
        if op_str == "GTE":
            return av >= tv
        if op_str == "LT":
            return av < tv
        if op_str == "LTE":
            return av <= tv

    raise UnsupportedOperatorError(f"Unhandled operator '{op_str}'.")


def select_temporal_observation(
    observations: List[dict],
    timeframe: Optional[str] = None,
    reference_date: Optional[date] = None,
) -> Tuple[Optional[dict], str]:
    """Deterministically pick the latest observation (optionally filtered by timeframe).

    Returns `(selected_observation_or_None, explanation_note)`.
    """
    if not observations:
        return None, "No observations recorded."

    # Sort deterministically by ISO date descending (missing dates sort last)
    ordered = sorted(
        observations,
        key=lambda o: str(o.get("date") or "0000-00-00"),
        reverse=True,
    )

    if timeframe:
        in_window = [
            o
            for o in ordered
            if is_date_within_timeframe(o.get("date"), timeframe, reference_date=reference_date)
        ]
        if not in_window:
            latest = ordered[0]
            return (
                None,
                f"No observation within '{timeframe}' (latest on record: {latest.get('date', 'unknown')}).",
            )
        return (
            in_window[0],
            f"Latest observation within '{timeframe}' (date={in_window[0].get('date', 'unknown')}).",
        )

    latest = ordered[0]
    return latest, f"Latest observation selected (date={latest.get('date', 'unknown')})."
