"""Strictly deterministic, rule-based Stage 3 classifier (no LLM or ML)."""

from __future__ import annotations

from typing import List, Optional

from classifier.schema_registry import DEFAULT_SCHEMA_REGISTRY, Neo4jSchemaRegistry
from core.models import (
    ClassifiedCriterion,
    Criterion,
    CriterionCategory,
    CriterionType,
    RoutingTag,
)

# Keywords indicating clinical nuances that require unstructured notes/imaging
UNSTRUCTURED_KEYWORDS = (
    "nyha",
    "ecog",
    "karnofsky",
    "histolog",
    "patholog",
    "radiolog",
    "measurable",
    "target lesion",
    "recist",
    "interstitial",
    "fibrosis",
    "ground-glass",
    "retinopathy",
    "brain metastas",
    "narrative",
    "impression",
    "decompensated",
    "poorly controlled",
    "intoleran",
)

DEMOGRAPHIC_FIELDS = {"age", "gender", "sex", "birth_date", "birth date"}


class RuleBasedCriteriaClassifier:
    """Classifies parsed JSON criteria strictly after Stage 2 using schema rules.

    Tags:
      - BASE_PRESCREEN: Core demographics, primary inclusion condition, and baseline inclusion meds.
      - STRUCTURED: Entities/fields guaranteed to exist in the Neo4j Schema Registry.
      - UNSTRUCTURED: Modalities/nuances absent from the Neo4j schema (imaging, ECOG, narrative, etc.).
    """

    def __init__(self, registry: Optional[Neo4jSchemaRegistry] = None) -> None:
        self.registry = registry or DEFAULT_SCHEMA_REGISTRY

    def classify_all(self, criteria: List[Criterion]) -> List[ClassifiedCriterion]:
        return [self.classify(c) for c in criteria]

    def classify(self, criterion: Criterion) -> ClassifiedCriterion:
        text_low = f"{criterion.entity} {criterion.raw_text}".lower()
        entity_low = criterion.entity.strip().lower()

        # Rule 1: Imaging / clinical assessment / "OTHER" always require unstructured RAG
        if criterion.category in {
            CriterionCategory.IMAGING,
            CriterionCategory.CLINICAL_ASSESSMENT,
            CriterionCategory.OTHER,
        }:
            return ClassifiedCriterion(
                criterion=criterion,
                routing_tag=RoutingTag.UNSTRUCTURED,
                schema_target=None,
                routing_reason=(
                    f"Category '{criterion.category.value}' is not modeled as structured "
                    "fields in Neo4j; routed to Milvus RAG + LLM verification."
                ),
            )

        # Rule 2: Nuanced clinical qualifiers (e.g., NYHA class, ECOG, retinopathy, brain mets)
        if any(kw in text_low for kw in UNSTRUCTURED_KEYWORDS):
            return ClassifiedCriterion(
                criterion=criterion,
                routing_tag=RoutingTag.UNSTRUCTURED,
                schema_target=None,
                routing_reason=(
                    "Criterion contains nuanced/narrative clinical qualifier absent from "
                    "structured Neo4j properties; routed to Milvus RAG."
                ),
            )

        # Rule 3: Demographics -> BASE_PRESCREEN
        if criterion.category == CriterionCategory.DEMOGRAPHICS or entity_low in DEMOGRAPHIC_FIELDS:
            if entity_low in DEMOGRAPHIC_FIELDS:
                prop = "gender" if entity_low in {"gender", "sex"} else ("age" if entity_low == "age" else "birth_date")
                return ClassifiedCriterion(
                    criterion=criterion,
                    routing_tag=RoutingTag.BASE_PRESCREEN,
                    schema_target=f"Patient.{prop}",
                    routing_reason=f"Core demographic field 'Patient.{prop}' is indexed in Neo4j.",
                )

        # Rule 4: Schema Registry lookup by category label
        label_map = {
            CriterionCategory.CONDITION: "Condition",
            CriterionCategory.MEDICATION: "Medication",
            CriterionCategory.LAB: "LabResult",
            CriterionCategory.PROCEDURE: "Procedure",
        }
        expected_label = label_map.get(criterion.category)
        mapping = self.registry.lookup(criterion.entity, label=expected_label)

        if mapping is not None:
            # Core inclusion condition / baseline inclusion medication -> BASE_PRESCREEN
            if criterion.type == CriterionType.INCLUSION and criterion.category in {
                CriterionCategory.CONDITION,
                CriterionCategory.MEDICATION,
            }:
                return ClassifiedCriterion(
                    criterion=criterion,
                    routing_tag=RoutingTag.BASE_PRESCREEN,
                    schema_target=f"(:Patient)-[:{mapping.relationship}]->(:{mapping.label} {{code:'{mapping.code}'}})",
                    routing_reason=(
                        f"Primary inclusion {mapping.label} '{mapping.canonical_name}' "
                        f"({mapping.code}) is used for base pre-screening in Neo4j."
                    ),
                )

            return ClassifiedCriterion(
                criterion=criterion,
                routing_tag=RoutingTag.STRUCTURED,
                schema_target=f"(:Patient)-[:{mapping.relationship}]->(:{mapping.label} {{code:'{mapping.code}'}})",
                routing_reason=(
                    f"Entity '{mapping.canonical_name}' ({mapping.code}) is guaranteed in "
                    f"the Neo4j Schema Registry via :{mapping.relationship}."
                ),
            )

        # Rule 5: Anything not present in the declarative schema registry -> UNSTRUCTURED
        return ClassifiedCriterion(
            criterion=criterion,
            routing_tag=RoutingTag.UNSTRUCTURED,
            schema_target=None,
            routing_reason=(
                f"Entity '{criterion.entity}' is not registered in the Neo4j Schema Registry; "
                "escalated to unstructured RAG to prevent false zero-patient results."
            ),
        )
