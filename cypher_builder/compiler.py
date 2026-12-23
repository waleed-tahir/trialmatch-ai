"""Deterministic parameterized Cypher query builder for Neo4j (TM-01, TM-02, TM-03, TM-06)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from classifier.schema_registry import DEFAULT_SCHEMA_REGISTRY, Neo4jSchemaRegistry
from core.models import (
    ClassifiedCriterion,
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionType,
    RoutingTag,
)
from core.operators import (
    UnsupportedOperatorError,
    parse_timeframe_days,
    validate_operator_value,
)
from core.security import validate_criterion_id, validate_patient_id

EXPLICIT_NEGATIVE_STATUSES_LIST = ["ruled_out", "denied", "negative", "absent_confirmed"]


@dataclass
class CompiledCypher:
    query: str
    params: Dict[str, Any] = field(default_factory=dict)
    criterion_ids: List[str] = field(default_factory=list)


class CypherQueryBuilder:
    """Compiles classified structured criteria into safe, parameterized Cypher queries."""

    def __init__(self, registry: Optional[Neo4jSchemaRegistry] = None) -> None:
        self.registry = registry or DEFAULT_SCHEMA_REGISTRY

    def _safe_param_key(self, criterion_id: str, suffix: str = "") -> str:
        safe = validate_criterion_id(criterion_id)
        clean = safe.lower().replace("-", "_")
        return f"{clean}_{suffix}" if suffix else clean

    def _predicate_for_criterion(
        self, criterion: Criterion
    ) -> Tuple[str, Dict[str, Any]]:
        c = criterion
        validate_operator_value(c.operator, c.value, timeframe=c.timeframe)
        pk = self._safe_param_key(c.criterion_id)
        params: Dict[str, Any] = {}
        is_exclusion = c.type == CriterionType.EXCLUSION
        negate_for_op = c.operator == CriterionOperator.NOT_EXISTS

        def apply_negation(expr: str) -> str:
            effective_neg = is_exclusion ^ negate_for_op
            return f"NOT {expr}" if effective_neg else expr

        # Demographics
        if c.category == CriterionCategory.DEMOGRAPHICS:
            prop = "gender" if c.entity.lower() in {"gender", "sex"} else "age"
            expr = self._scalar_comparison(f"p.{prop}", c.operator, c.value, pk, params, timeframe=c.timeframe)
            return (f"NOT ({expr})" if is_exclusion else expr), params

        # Condition (TM-02 timeframe + TM-03 negative status filtering)
        if c.category == CriterionCategory.CONDITION:
            mapping = self.registry.lookup(c.entity, label="Condition")
            code = mapping.code if mapping else c.entity
            params[f"{pk}_code"] = code
            params[f"{pk}_neg_statuses"] = EXPLICIT_NEGATIVE_STATUSES_LIST
            where_parts = [f"NOT coalesce(toLower(r.status), 'active') IN ${pk}_neg_statuses"]
            if c.timeframe:
                params[f"{pk}_days"] = parse_timeframe_days(c.timeframe)
                where_parts.append(f"date(r.diagnosed_date) >= date() - duration({{days: ${pk}_days}})")
            match_expr = (
                f"EXISTS {{ MATCH (p)-[r:HAS_CONDITION]->(:Condition {{code: ${pk}_code}}) "
                f"WHERE {' AND '.join(where_parts)} }}"
            )
            return apply_negation(match_expr), params

        # Medication (TM-02 timeframe + TM-03 negative status filtering)
        if c.category == CriterionCategory.MEDICATION:
            mapping = self.registry.lookup(c.entity, label="Medication")
            code = mapping.code if mapping else c.entity
            params[f"{pk}_code"] = code
            params[f"{pk}_neg_statuses"] = EXPLICIT_NEGATIVE_STATUSES_LIST
            where_parts = [f"NOT coalesce(toLower(r.status), 'active') IN ${pk}_neg_statuses"]
            if c.timeframe:
                params[f"{pk}_days"] = parse_timeframe_days(c.timeframe)
                where_parts.append(f"date(r.start_date) >= date() - duration({{days: ${pk}_days}})")
            match_expr = (
                f"EXISTS {{ MATCH (p)-[r:TAKES_MEDICATION]->(:Medication {{code: ${pk}_code}}) "
                f"WHERE {' AND '.join(where_parts)} }}"
            )
            return apply_negation(match_expr), params

        # Procedure (TM-02 timeframe filtering)
        if c.category == CriterionCategory.PROCEDURE:
            mapping = self.registry.lookup(c.entity, label="Procedure")
            code = mapping.code if mapping else c.entity
            params[f"{pk}_code"] = code
            if c.timeframe:
                params[f"{pk}_days"] = parse_timeframe_days(c.timeframe)
                match_expr = (
                    f"EXISTS {{ MATCH (p)-[r:HAD_PROCEDURE]->(:Procedure {{code: ${pk}_code}}) "
                    f"WHERE date(r.date) >= date() - duration({{days: ${pk}_days}}) }}"
                )
            else:
                match_expr = f"EXISTS {{ MATCH (p)-[:HAD_PROCEDURE]->(:Procedure {{code: ${pk}_code}}) }}"
            return apply_negation(match_expr), params

        # Lab Result (TM-02: deterministic latest observation in Neo4j 5 EXISTS subquery)
        if c.category == CriterionCategory.LAB:
            mapping = self.registry.lookup(c.entity, label="LabResult")
            name = mapping.canonical_name if mapping else c.entity
            params[f"{pk}_lab"] = name
            val_cmp = self._scalar_comparison("lr_rel.value", c.operator, c.value, pk, params, timeframe=c.timeframe)
            if c.timeframe:
                params[f"{pk}_days"] = parse_timeframe_days(c.timeframe)
                lab_expr = (
                    f"EXISTS {{ MATCH (p)-[lr_rel:HAS_LAB]->(lr:LabResult {{name: ${pk}_lab}}) "
                    f"WHERE date(lr_rel.date) >= date() - duration({{days: ${pk}_days}}) "
                    f"WITH lr_rel ORDER BY lr_rel.date DESC LIMIT 1 "
                    f"WHERE {val_cmp} }}"
                )
            else:
                lab_expr = (
                    f"EXISTS {{ MATCH (p)-[lr_rel:HAS_LAB]->(lr:LabResult {{name: ${pk}_lab}}) "
                    f"WITH lr_rel ORDER BY lr_rel.date DESC LIMIT 1 "
                    f"WHERE {val_cmp} }}"
                )
            return (f"NOT {lab_expr}" if is_exclusion else lab_expr), params

        raise ValueError(f"Cannot compile non-structured criterion '{c.criterion_id}' to Cypher.")

    def _scalar_comparison(
        self,
        lhs: str,
        op: CriterionOperator,
        value: Any,
        pk: str,
        params: Dict[str, Any],
        timeframe: Optional[str] = None,
    ) -> str:
        validate_operator_value(op, value, timeframe=timeframe)
        if op == CriterionOperator.BETWEEN:
            params[f"{pk}_min"] = value[0]
            params[f"{pk}_max"] = value[1]
            return f"({lhs} >= ${pk}_min AND {lhs} <= ${pk}_max)"
        if op == CriterionOperator.EQ:
            params[f"{pk}_val"] = value
            return f"{lhs} = ${pk}_val"
        if op == CriterionOperator.NEQ:
            params[f"{pk}_val"] = value
            return f"{lhs} <> ${pk}_val"
        if op == CriterionOperator.GT:
            params[f"{pk}_val"] = value
            return f"{lhs} > ${pk}_val"
        if op == CriterionOperator.GTE:
            params[f"{pk}_val"] = value
            return f"{lhs} >= ${pk}_val"
        if op == CriterionOperator.LT:
            params[f"{pk}_val"] = value
            return f"{lhs} < ${pk}_val"
        if op == CriterionOperator.LTE:
            params[f"{pk}_val"] = value
            return f"{lhs} <= ${pk}_val"
        if op == CriterionOperator.IN:
            params[f"{pk}_vals"] = value
            return f"{lhs} IN ${pk}_vals"
        if op == CriterionOperator.EXISTS:
            return f"{lhs} IS NOT NULL"
        if op == CriterionOperator.NOT_EXISTS:
            return f"{lhs} IS NULL"
        if op == CriterionOperator.WITHIN_TIMEFRAME:
            return f"{lhs} IS NOT NULL"
        raise UnsupportedOperatorError(f"Unsupported Cypher operator: {op!r}")

    def build_combined_query(self, criteria: List[ClassifiedCriterion]) -> CompiledCypher:
        """Primary path: single parameterized Cypher query combining BASE_PRESCREEN + STRUCTURED."""
        eligible = [
            cc for cc in criteria if cc.routing_tag in {RoutingTag.BASE_PRESCREEN, RoutingTag.STRUCTURED}
        ]
        if not eligible:
            return CompiledCypher(
                query="MATCH (p:Patient) RETURN p.patient_id AS patient_id ORDER BY p.patient_id",
                params={},
                criterion_ids=[],
            )

        clauses: List[str] = []
        params: Dict[str, Any] = {}
        cids: List[str] = []
        for cc in eligible:
            clause, c_params = self._predicate_for_criterion(cc.criterion)
            clauses.append(clause)
            params.update(c_params)
            cids.append(cc.criterion.criterion_id)

        where_block = "\n  AND ".join(clauses)
        query = (
            "MATCH (p:Patient)\n"
            f"WHERE {where_block}\n"
            "RETURN DISTINCT p.patient_id AS patient_id\n"
            "ORDER BY p.patient_id"
        )
        return CompiledCypher(query=query, params=params, criterion_ids=cids)

    def build_prescreen_query(self, criteria: List[ClassifiedCriterion]) -> CompiledCypher:
        """Fallback Step 2a: relaxed query using only BASE_PRESCREEN criteria."""
        base = [cc for cc in criteria if cc.routing_tag == RoutingTag.BASE_PRESCREEN]
        if not base:
            return CompiledCypher(
                query="MATCH (p:Patient) RETURN p.patient_id AS patient_id ORDER BY p.patient_id",
                params={},
                criterion_ids=[],
            )

        clauses: List[str] = []
        params: Dict[str, Any] = {}
        cids: List[str] = []
        for cc in base:
            clause, c_params = self._predicate_for_criterion(cc.criterion)
            clauses.append(clause)
            params.update(c_params)
            cids.append(cc.criterion.criterion_id)

        where_block = "\n  AND ".join(clauses)
        query = (
            "MATCH (p:Patient)\n"
            f"WHERE {where_block}\n"
            "RETURN DISTINCT p.patient_id AS patient_id\n"
            "ORDER BY p.patient_id"
        )
        return CompiledCypher(query=query, params=params, criterion_ids=cids)

    def build_atomic_query(
        self,
        classified: ClassifiedCriterion,
        patient_ids: List[str],
    ) -> CompiledCypher:
        """Fallback Step 2b: individual parameterized Cypher query scoped to $patient_ids."""
        safe_pids = [validate_patient_id(pid) for pid in patient_ids]
        clause, params = self._predicate_for_criterion(classified.criterion)
        params["patient_ids"] = safe_pids
        query = (
            "MATCH (p:Patient)\n"
            "WHERE p.patient_id IN $patient_ids\n"
            f"  AND {clause}\n"
            "RETURN DISTINCT p.patient_id AS patient_id\n"
            "ORDER BY p.patient_id"
        )
        return CompiledCypher(
            query=query,
            params=params,
            criterion_ids=[classified.criterion.criterion_id],
        )
