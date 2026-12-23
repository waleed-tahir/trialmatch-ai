"""Automated Neo4j schema bootstrapper, idempotent data loader, and smoke test."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.config import get_settings  # noqa: E402
from scripts.generate_synthetic_data import OUTPUT_DIR, build_synthetic_dataset  # noqa: E402

CONSTRAINTS_AND_INDEXES = [
    "CREATE CONSTRAINT patient_id_unique IF NOT EXISTS FOR (p:Patient) REQUIRE p.patient_id IS UNIQUE",
    "CREATE CONSTRAINT condition_code_unique IF NOT EXISTS FOR (c:Condition) REQUIRE c.code IS UNIQUE",
    "CREATE CONSTRAINT medication_code_unique IF NOT EXISTS FOR (m:Medication) REQUIRE m.code IS UNIQUE",
    "CREATE CONSTRAINT procedure_code_unique IF NOT EXISTS FOR (pr:Procedure) REQUIRE pr.code IS UNIQUE",
    "CREATE CONSTRAINT allergy_code_unique IF NOT EXISTS FOR (a:Allergy) REQUIRE a.code IS UNIQUE",
    "CREATE CONSTRAINT immunization_cvx_unique IF NOT EXISTS FOR (im:Immunization) REQUIRE im.cvx_code IS UNIQUE",
    "CREATE INDEX lab_name_idx IF NOT EXISTS FOR (l:LabResult) ON (l.name)",
]


def wait_for_neo4j(driver, timeout_s: int = 90) -> None:
    start = time.time()
    while time.time() - start < timeout_s:
        try:
            driver.verify_connectivity()
            print("Neo4j Bolt endpoint is ready.")
            return
        except Exception:
            time.sleep(2)
    raise TimeoutError(f"Neo4j did not become ready within {timeout_s} seconds.")


def load_patients() -> list:
    path = OUTPUT_DIR / "patients.json"
    if path.exists():
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    patients, _ = build_synthetic_dataset()
    return patients


def main() -> int:
    from neo4j import GraphDatabase  # type: ignore

    cfg = get_settings()
    driver = GraphDatabase.driver(cfg.neo4j_uri, auth=(cfg.neo4j_user, cfg.neo4j_password))
    try:
        wait_for_neo4j(driver)
        patients = load_patients()

        with driver.session(database=cfg.neo4j_database) as session:
            for cypher in CONSTRAINTS_AND_INDEXES:
                session.run(cypher)
            print(f"Applied {len(CONSTRAINTS_AND_INDEXES)} Neo4j constraints/indexes.")

            for p in patients:
                session.run(
                    """
                    MERGE (pt:Patient {patient_id: $patient_id})
                    SET pt.name = $name, pt.age = $age, pt.gender = $gender, pt.birth_date = $birth_date,
                        pt.mrn = $mrn, pt.race_ethnicity = $race_ethnicity, pt.insurance_type = $insurance_type,
                        pt.city_state = $city_state, pt.biological_sex = $biological_sex,
                        pt.gender_identity = $gender_identity
                    """,
                    patient_id=p["patient_id"],
                    name=p["name"],
                    age=p["age"],
                    gender=p["gender"],
                    birth_date=p["birth_date"],
                    mrn=p.get("mrn"),
                    race_ethnicity=p.get("race_ethnicity"),
                    insurance_type=p.get("insurance_type"),
                    city_state=p.get("city_state"),
                    biological_sex=p.get("biological_sex"),
                    gender_identity=p.get("gender_identity"),
                )
                for cond in p.get("conditions", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (c:Condition {code: $code})
                        SET c.name = $name
                        MERGE (pt)-[r:HAS_CONDITION]->(c)
                        SET r.diagnosed_date = $date, r.status = $status
                        """,
                        pid=p["patient_id"], code=cond["code"], name=cond["name"],
                        date=cond.get("diagnosed_date"), status=cond.get("status", "active"),
                    )
                for med in p.get("medications", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (m:Medication {code: $code})
                        SET m.name = $name
                        MERGE (pt)-[r:TAKES_MEDICATION]->(m)
                        SET r.start_date = $start_date, r.end_date = $end_date,
                            r.dosage = $dosage, r.status = $status
                        """,
                        pid=p["patient_id"], code=med["code"], name=med["name"],
                        start_date=med.get("start_date"), end_date=med.get("end_date"),
                        dosage=med.get("dosage"), status=med.get("status", "active"),
                    )
                for lab in p.get("labs", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (l:LabResult {code: $code})
                        SET l.name = $name
                        MERGE (pt)-[r:HAS_LAB {date: $date}]->(l)
                        SET r.value = $value, r.unit = $unit
                        """,
                        pid=p["patient_id"], code=lab["code"], name=lab["name"],
                        date=lab.get("date"), value=lab["value"], unit=lab.get("unit"),
                    )
                for proc in p.get("procedures", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (pr:Procedure {code: $code})
                        SET pr.name = $name
                        MERGE (pt)-[r:HAD_PROCEDURE {date: $date}]->(pr)
                        """,
                        pid=p["patient_id"], code=proc["code"], name=proc["name"],
                        date=proc.get("date"),
                    )
                for alg in p.get("allergies", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (a:Allergy {code: $code})
                        SET a.substance = $substance, a.category = $category
                        MERGE (pt)-[r:HAS_ALLERGY]->(a)
                        SET r.reaction = $reaction, r.severity = $severity, r.status = $status
                        """,
                        pid=p["patient_id"], code=alg["code"], substance=alg["substance"],
                        category=alg.get("category", "drug"), reaction=alg.get("reaction"),
                        severity=alg.get("severity", "moderate"), status=alg.get("status", "active"),
                    )
                for im in p.get("immunizations", []):
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (v:Immunization {cvx_code: $cvx_code})
                        SET v.vaccine = $vaccine
                        MERGE (pt)-[r:RECEIVED_IMMUNIZATION {date: $date}]->(v)
                        SET r.status = $status
                        """,
                        pid=p["patient_id"], cvx_code=im["cvx_code"], vaccine=im["vaccine"],
                        date=im.get("date"), status=im.get("status", "completed"),
                    )
                if p.get("vitals"):
                    vt = p["vitals"]
                    session.run(
                        """
                        MATCH (pt:Patient {patient_id: $pid})
                        MERGE (pt)-[r:HAS_VITALS {date: $date}]->(vs:VitalSnapshot {patient_id: $pid, date: $date})
                        SET vs.bp_systolic = $bp_sys, vs.bp_diastolic = $bp_dia, vs.heart_rate = $hr,
                            vs.bmi = $bmi, vs.spo2_pct = $spo2, vs.temperature_c = $temp, vs.ecg_summary = $ecg
                        """,
                        pid=p["patient_id"], date=vt["date"], bp_sys=vt["bp_systolic"],
                        bp_dia=vt["bp_diastolic"], hr=vt["heart_rate"], bmi=vt["bmi"],
                        spo2=vt["spo2_pct"], temp=vt["temperature_c"], ecg=vt["ecg_summary"],
                    )

            node_count = session.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            rel_count = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
            pt_count = session.run("MATCH (p:Patient) RETURN count(p) AS c").single()["c"]
            print(f"Smoke test passed: {pt_count} Patients, {node_count} total nodes, {rel_count} relationships.")
    finally:
        driver.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
