"""TM-07: Shared behavioral contract conformance tests for BOTH graph adapters."""

from datetime import date
from typing import Any, Dict, List

from core.models import (
    Criterion,
    CriterionCategory,
    CriterionOperator,
    CriterionStatus,
    CriterionType,
    EvidenceState,
)
from reconciliation.neo4j_adapter import InMemoryGraphAdapter, Neo4jGraphAdapter

REF_DATE = date(2026, 12, 1)


def _sample_patients() -> List[Dict[str, Any]]:
    return [
        {
            "patient_id": "PT-C1",
            "name": "Contract One",
            "age": 55,
            "gender": "Female",
            "birth_date": "1971-01-01",
            "conditions": [
                {"code": "E11", "name": "Type 2 Diabetes Mellitus", "status": "active", "diagnosed_date": "2020-05-01"},
                {"code": "I50", "name": "Heart Failure", "status": "ruled_out", "diagnosed_date": "2026-10-01"},
            ],
            "medications": [
                {"code": "RX6809", "name": "Metformin", "status": "active", "dosage": "500mg QD", "start_date": "2021-01-01"},
                {"code": "RX6809", "name": "Metformin", "status": "active", "dosage": "1000mg BID", "start_date": "2026-10-15"},
                {"code": "RX1547545", "name": "Pembrolizumab", "status": "ruled_out", "dosage": "N/A", "start_date": "2026-09-01"},
            ],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.0, "unit": "%", "date": "2026-01-10"},
                {"code": "4548-4", "name": "HbA1c", "value": 11.2, "unit": "%", "date": "2026-11-15"},
            ],
            "procedures": [
                {"code": "71250", "name": "CT Chest", "date": "2026-11-01"},
            ],
        }
    ]


class _FakeResult:
    def __init__(self, rows: List[Dict[str, Any]]) -> None:
        self._rows = rows

    def __iter__(self):
        return iter(self._rows)

    def single(self):
        return self._rows[0] if self._rows else None


class _FakeSession:
    def __init__(self, patients: List[Dict[str, Any]]) -> None:
        self._by_id = {p["patient_id"]: p for p in patients}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def run(self, query: str, **params):
        if "RETURN p.patient_id AS patient_id, p.name AS name" in query:
            pids = set(params.get("pids", []))
            return _FakeResult([
                {"patient_id": p["patient_id"], "name": p["name"], "age": p["age"], "gender": p["gender"]}
                for pid, p in self._by_id.items() if pid in pids
            ])
        pid = params.get("pid")
        p = self._by_id.get(pid)
        if not p:
            return _FakeResult([])
        if "RETURN p.age AS age, p.gender AS gender" in query:
            return _FakeResult([{"age": p["age"], "gender": p["gender"]}])
        if "HAS_CONDITION" in query:
            code = params["code"]
            return _FakeResult([
                {"name": c["name"], "code": c["code"], "status": c.get("status", "active"), "date": c.get("diagnosed_date")}
                for c in p.get("conditions", []) if c["code"] == code
            ])
        if "TAKES_MEDICATION" in query:
            code = params["code"]
            return _FakeResult([
                {"name": m["name"], "code": m["code"], "dosage": m.get("dosage"), "status": m.get("status", "active"), "date": m.get("start_date")}
                for m in p.get("medications", []) if m["code"] == code
            ])
        if "HAS_LAB" in query:
            name = params["name"]
            rows = [
                {"name": l["name"], "value": l["value"], "unit": l.get("unit", ""), "date": l.get("date")}
                for l in p.get("labs", []) if l["name"].lower() == name.lower()
            ]
            rows.sort(key=lambda r: r["date"] or "", reverse=True)
            return _FakeResult(rows)
        if "HAD_PROCEDURE" in query:
            code = params["code"]
            rows = [
                {"name": pr["name"], "code": pr["code"], "date": pr.get("date")}
                for pr in p.get("procedures", []) if pr["code"] == code
            ]
            return _FakeResult(rows)
        return _FakeResult([])


class _FakeDriver:
    def __init__(self, patients: List[Dict[str, Any]]) -> None:
        self._patients = patients

    def session(self, database=None):
        return _FakeSession(self._patients)

    def close(self):
        pass


def _make_mock_neo4j_adapter(patients: List[Dict[str, Any]]) -> Neo4jGraphAdapter:
    adapter = Neo4jGraphAdapter.__new__(Neo4jGraphAdapter)
    from classifier.schema_registry import DEFAULT_SCHEMA_REGISTRY
    from core.config import Settings

    adapter.settings = Settings()
    adapter.registry = DEFAULT_SCHEMA_REGISTRY
    adapter.reference_date = REF_DATE
    adapter._driver = _FakeDriver(patients)
    return adapter


def _run_contract(adapter):
    # 1. Patient profiles
    profs = adapter.get_patient_profiles(["PT-C1"])
    assert profs["PT-C1"]["name"] == "Contract One"

    # 2. Demographics BETWEEN
    age_ok = Criterion(
        criterion_id="INC-01", type=CriterionType.INCLUSION, category=CriterionCategory.DEMOGRAPHICS,
        entity="Age", operator=CriterionOperator.BETWEEN, value=[18, 75], unit="years", raw_text="Age 18-75",
    )
    ev_age = adapter.evaluate_structured_criterion_detailed("PT-C1", age_ok, reference_date=REF_DATE)
    assert ev_age.status == CriterionStatus.MATCH
    assert ev_age.evidence_state == EvidenceState.POSITIVE
    assert ev_age.provenance

    # 3. Latest lab (11.2%) beats stale lab (8.0%)
    hba1c = Criterion(
        criterion_id="INC-02", type=CriterionType.INCLUSION, category=CriterionCategory.LAB,
        entity="HbA1c", operator=CriterionOperator.BETWEEN, value=[7.5, 10.5], unit="%", raw_text="HbA1c 7.5-10.5%",
    )
    ev_lab = adapter.evaluate_structured_criterion_detailed("PT-C1", hba1c, reference_date=REF_DATE)
    assert ev_lab.status == CriterionStatus.NO_MATCH
    assert ev_lab.evidence_state == EvidenceState.NEGATIVE
    assert ev_lab.provenance[0].value_raw == 11.2

    # 4. Condition out-of-timeframe -> INSUFFICIENT_DATA / ABSENT_UNDOCUMENTED
    t2dm_recent = Criterion(
        criterion_id="INC-03", type=CriterionType.INCLUSION, category=CriterionCategory.CONDITION,
        entity="Type 2 Diabetes Mellitus", operator=CriterionOperator.WITHIN_TIMEFRAME,
        value=True, timeframe="last 6 months", raw_text="T2DM diagnosed within 6 months",
    )
    ev_old = adapter.evaluate_structured_criterion_detailed("PT-C1", t2dm_recent, reference_date=REF_DATE)
    assert ev_old.status == CriterionStatus.INSUFFICIENT_DATA
    assert ev_old.evidence_state == EvidenceState.ABSENT_UNDOCUMENTED
    assert "last 6 months" in ev_old.explanation

    # 5. Ruled-out condition -> explicit NEGATIVE
    hf = Criterion(
        criterion_id="EXC-01", type=CriterionType.EXCLUSION, category=CriterionCategory.CONDITION,
        entity="Heart Failure", operator=CriterionOperator.EXISTS, value=True, raw_text="Heart Failure",
    )
    ev_hf = adapter.evaluate_structured_criterion_detailed("PT-C1", hf, reference_date=REF_DATE)
    assert ev_hf.status == CriterionStatus.NO_MATCH
    assert ev_hf.evidence_state == EvidenceState.NEGATIVE

    # 6. Absent condition -> ABSENT_UNDOCUMENTED
    preg = Criterion(
        criterion_id="EXC-02", type=CriterionType.EXCLUSION, category=CriterionCategory.CONDITION,
        entity="Pregnancy", operator=CriterionOperator.EXISTS, value=True, raw_text="Pregnancy",
    )
    ev_preg = adapter.evaluate_structured_criterion_detailed("PT-C1", preg, reference_date=REF_DATE)
    assert ev_preg.status == CriterionStatus.INSUFFICIENT_DATA
    assert ev_preg.evidence_state == EvidenceState.ABSENT_UNDOCUMENTED

    # 7. Medication latest (1000mg BID) & ruled-out
    met = Criterion(
        criterion_id="INC-04", type=CriterionType.INCLUSION, category=CriterionCategory.MEDICATION,
        entity="Metformin", operator=CriterionOperator.EXISTS, value=True, raw_text="Metformin",
    )
    ev_met = adapter.evaluate_structured_criterion_detailed("PT-C1", met, reference_date=REF_DATE)
    assert ev_met.status == CriterionStatus.MATCH
    assert ev_met.provenance[0].value_raw == "1000mg BID"

    pembro = Criterion(
        criterion_id="EXC-03", type=CriterionType.EXCLUSION, category=CriterionCategory.MEDICATION,
        entity="Pembrolizumab", operator=CriterionOperator.EXISTS, value=True, raw_text="Pembrolizumab",
    )
    ev_pembro = adapter.evaluate_structured_criterion_detailed("PT-C1", pembro, reference_date=REF_DATE)
    assert ev_pembro.status == CriterionStatus.NO_MATCH
    assert ev_pembro.evidence_state == EvidenceState.NEGATIVE

    # 8. Procedure
    ct = Criterion(
        criterion_id="INC-05", type=CriterionType.INCLUSION, category=CriterionCategory.PROCEDURE,
        entity="CT Chest", operator=CriterionOperator.WITHIN_TIMEFRAME, value=True,
        timeframe="last 3 months", raw_text="CT Chest within 3 months",
    )
    ev_ct = adapter.evaluate_structured_criterion_detailed("PT-C1", ct, reference_date=REF_DATE)
    assert ev_ct.status == CriterionStatus.MATCH
    assert ev_ct.evidence_state == EvidenceState.POSITIVE


def test_in_memory_adapter_conforms_to_contract():
    _run_contract(InMemoryGraphAdapter(patients=_sample_patients(), reference_date=REF_DATE))


def test_neo4j_adapter_conforms_to_contract():
    _run_contract(_make_mock_neo4j_adapter(_sample_patients()))
