"""Programmatic converter from structured intermediate JSON back into clear NLP."""

from __future__ import annotations

from core.models import Criterion, CriterionCategory, CriterionOperator


def _format_unit(unit: str | None) -> str:
    if not unit:
        return ""
    return unit if unit == "%" else f" {unit}"


def serialize_criterion_to_nlp(criterion: Criterion) -> str:
    """Deterministically serialize a `Criterion` JSON object into an unambiguous sentence."""
    c = criterion
    unit_str = _format_unit(c.unit)
    timeframe_str = f" within the {c.timeframe}" if c.timeframe else ""

    if c.category == CriterionCategory.LAB:
        if c.operator == CriterionOperator.BETWEEN and isinstance(c.value, list) and len(c.value) == 2:
            return (
                f"Patient has an {c.entity} lab measurement between "
                f"{c.value[0]}{unit_str} and {c.value[1]}{unit_str}{timeframe_str}."
            )
        op_phrase = {
            CriterionOperator.EQ: "equal to",
            CriterionOperator.NEQ: "not equal to",
            CriterionOperator.GT: "greater than",
            CriterionOperator.GTE: "greater than or equal to",
            CriterionOperator.LT: "less than",
            CriterionOperator.LTE: "less than or equal to",
        }.get(c.operator, "documented as")
        if c.value is not None and op_phrase != "documented as":
            return (
                f"Patient has an {c.entity} lab measurement {op_phrase} "
                f"{c.value}{unit_str}{timeframe_str}."
            )
        return f"Patient has a documented {c.entity} lab measurement{timeframe_str}."

    if c.category == CriterionCategory.DEMOGRAPHICS:
        if c.operator == CriterionOperator.BETWEEN and isinstance(c.value, list) and len(c.value) == 2:
            return f"Patient {c.entity.lower()} is between {c.value[0]} and {c.value[1]}{unit_str}."
        if c.operator == CriterionOperator.GTE:
            return f"Patient {c.entity.lower()} is greater than or equal to {c.value}{unit_str}."
        if c.operator == CriterionOperator.LTE:
            return f"Patient {c.entity.lower()} is less than or equal to {c.value}{unit_str}."
        return f"Patient {c.entity.lower()} is {c.value}{unit_str}."

    if c.category == CriterionCategory.MEDICATION:
        if c.operator == CriterionOperator.NOT_EXISTS:
            return f"Patient has no documented use of medication {c.entity}{timeframe_str}."
        return f"Patient has documented active or prior use of medication {c.entity}{timeframe_str}."

    if c.category == CriterionCategory.CLINICAL_ASSESSMENT:
        if c.operator == CriterionOperator.BETWEEN and isinstance(c.value, list) and len(c.value) == 2:
            return (
                f"Patient has a documented {c.entity} between "
                f"{c.value[0]} and {c.value[1]}{timeframe_str}."
            )
        if c.operator in {CriterionOperator.LTE, CriterionOperator.GTE, CriterionOperator.EQ} and c.value is not None:
            word = {
                CriterionOperator.LTE: "less than or equal to",
                CriterionOperator.GTE: "greater than or equal to",
                CriterionOperator.EQ: "equal to",
            }[c.operator]
            return f"Patient has a documented {c.entity} {word} {c.value}{timeframe_str}."
        return f"Patient has clinical documentation of {c.entity}{timeframe_str}."

    if c.category == CriterionCategory.IMAGING:
        if c.operator == CriterionOperator.NOT_EXISTS:
            return f"Patient imaging shows no evidence of {c.entity}{timeframe_str}."
        return f"Patient imaging documents {c.entity}{timeframe_str}."

    if c.category == CriterionCategory.CONDITION:
        if c.operator == CriterionOperator.NOT_EXISTS:
            return f"Patient has no documented history of {c.entity}{timeframe_str}."
        return f"Patient has documented diagnosis or history of {c.entity}{timeframe_str}."

    return f"Patient satisfies clinical criterion: {c.raw_text.rstrip('.')}{timeframe_str}."
