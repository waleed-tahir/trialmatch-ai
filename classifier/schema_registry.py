"""Declarative Neo4j Schema Registry defining supported structured entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


@dataclass(frozen=True)
class EntityMapping:
    label: str
    relationship: str
    canonical_name: str
    code: str
    property_key: str = "name"
    aliases: List[str] = field(default_factory=list)


@dataclass
class Neo4jSchemaRegistry:
    """Declarative single source of truth for what exists in Neo4j."""

    node_properties: Dict[str, Set[str]] = field(
        default_factory=lambda: {
            "Patient": {"patient_id", "name", "age", "gender", "birth_date"},
            "Condition": {"code", "name"},
            "Medication": {"code", "name"},
            "LabResult": {"code", "name"},
            "Procedure": {"code", "name"},
        }
    )
    relationships: Dict[str, str] = field(
        default_factory=lambda: {
            "HAS_CONDITION": "(:Patient)-[:HAS_CONDITION {diagnosed_date, status}]->(:Condition)",
            "TAKES_MEDICATION": "(:Patient)-[:TAKES_MEDICATION {start_date, end_date, dosage, status}]->(:Medication)",
            "HAS_LAB": "(:Patient)-[:HAS_LAB {date, value, unit}]->(:LabResult)",
            "HAD_PROCEDURE": "(:Patient)-[:HAD_PROCEDURE {date}]->(:Procedure)",
        }
    )
    entities: List[EntityMapping] = field(
        default_factory=lambda: [
            # Conditions (ICD-10 codes)
            EntityMapping("Condition", "HAS_CONDITION", "Type 2 Diabetes Mellitus", "E11", aliases=["t2dm", "type 2 diabetes", "diabetes mellitus type 2"]),
            EntityMapping("Condition", "HAS_CONDITION", "Non-Small Cell Lung Cancer", "C34.9", aliases=["nsclc", "lung cancer"]),
            EntityMapping("Condition", "HAS_CONDITION", "Heart Failure", "I50", aliases=["congestive heart failure", "chf"]),
            EntityMapping("Condition", "HAS_CONDITION", "Hypertension", "I10", aliases=["high blood pressure"]),
            EntityMapping("Condition", "HAS_CONDITION", "Chronic Kidney Disease", "N18", aliases=["ckd"]),
            EntityMapping("Condition", "HAS_CONDITION", "Pregnancy", "Z33.1", aliases=["pregnant"]),
            EntityMapping("Condition", "HAS_CONDITION", "COVID-19", "U07.1", aliases=["sars-cov-2", "covid"]),
            # Medications (RxNorm-like codes)
            EntityMapping("Medication", "TAKES_MEDICATION", "Metformin", "RX6809", aliases=["glucophage"]),
            EntityMapping("Medication", "TAKES_MEDICATION", "Insulin", "RX5856", aliases=["insulin glargine"]),
            EntityMapping("Medication", "TAKES_MEDICATION", "Pembrolizumab", "RX1547545", aliases=["keytruda"]),
            EntityMapping("Medication", "TAKES_MEDICATION", "Remdesivir", "RX2284718", aliases=["veklury"]),
            EntityMapping("Medication", "TAKES_MEDICATION", "Semaglutide", "RX1991302", aliases=["ozempic"]),
            # Labs (LOINC-like codes)
            EntityMapping("LabResult", "HAS_LAB", "HbA1c", "4548-4", aliases=["hemoglobin a1c", "a1c", "glycated hemoglobin"]),
            EntityMapping("LabResult", "HAS_LAB", "eGFR", "33914-3", aliases=["estimated glomerular filtration rate", "glomerular filtration rate"]),
            EntityMapping("LabResult", "HAS_LAB", "Creatinine", "2160-0", aliases=["serum creatinine"]),
            # Procedures (CPT-like codes)
            EntityMapping("Procedure", "HAD_PROCEDURE", "CT Chest", "71250", aliases=["chest ct procedure"]),
            EntityMapping("Procedure", "HAD_PROCEDURE", "Coronary Angiography", "93458", aliases=["angiogram"]),
        ]
    )

    def lookup(self, entity: str, label: Optional[str] = None) -> Optional[EntityMapping]:
        target = entity.strip().lower()
        for mapping in self.entities:
            if label and mapping.label != label:
                continue
            if mapping.canonical_name.lower() == target:
                return mapping
            if mapping.code.lower() == target:
                return mapping
            if any(alias.lower() == target or alias.lower() in target for alias in mapping.aliases):
                return mapping
            if mapping.canonical_name.lower() in target:
                return mapping
        return None


DEFAULT_SCHEMA_REGISTRY = Neo4jSchemaRegistry()
