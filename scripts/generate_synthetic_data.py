"""Reproducible, seeded synthetic clinical dataset generator (24 patients).

Generates matching structured Neo4j graph records AND unstructured clinical documents
engineered around 5 test personas for NCT05123456 (T2DM), NCT06009876 (NSCLC), and
NCT04280705 (COVID-19):
  1. Clean Eligible Matches
  2. Clear Exclusions
  3. Structured-Gap Fallback Cases
  4. Cross-Source Conflict Cases (4 explicit contradictions)
  5. Insufficient Data Cases

Outputs:
  data/generated/patients.json
  data/generated/documents.json
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "data" / "generated"


def build_synthetic_dataset(seed: int = 42) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
    rng = random.Random(seed)
    _ = rng  # Seed reserved for deterministic expansion

    patients: List[Dict[str, Any]] = [
        # --- T2DM Cohort (NCT05123456) ---
        {
            "patient_id": "PT-1001",
            "name": "Elena Rostova",
            "age": 54,
            "gender": "Female",
            "birth_date": "1972-04-12",
            "persona": "clean_eligible_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2019-06-15", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2020-01-10", "end_date": None, "dosage": "1000mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.4, "unit": "%", "date": "2026-11-18"},
                {"code": "33914-3", "name": "eGFR", "value": 72, "unit": "mL/min/1.73m2", "date": "2026-11-18"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1002",
            "name": "Marcus Vance",
            "age": 61,
            "gender": "Male",
            "birth_date": "1965-09-22",
            "persona": "clean_eligible_t2dm",
            "conditions": [
                {"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2017-03-08", "status": "active"},
                {"code": "I10", "name": "Hypertension", "diagnosed_date": "2018-05-01", "status": "active"},
            ],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2018-02-01", "end_date": None, "dosage": "850mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 9.1, "unit": "%", "date": "2026-11-25"},
                {"code": "33914-3", "name": "eGFR", "value": 64, "unit": "mL/min/1.73m2", "date": "2026-11-25"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1003",
            "name": "Priya Nair",
            "age": 48,
            "gender": "Female",
            "birth_date": "1978-11-03",
            "persona": "clean_eligible_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2021-08-19", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2021-09-01", "end_date": None, "dosage": "500mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 7.9, "unit": "%", "date": "2026-12-01"},
                {"code": "33914-3", "name": "eGFR", "value": 88, "unit": "mL/min/1.73m2", "date": "2026-12-01"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1004",
            "name": "David Chen",
            "age": 67,
            "gender": "Male",
            "birth_date": "1959-02-14",
            "persona": "conflict_heart_failure_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2015-07-04", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2016-01-12", "end_date": None, "dosage": "1000mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.8, "unit": "%", "date": "2026-11-10"},
                {"code": "33914-3", "name": "eGFR", "value": 58, "unit": "mL/min/1.73m2", "date": "2026-11-10"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1005",
            "name": "Hannah Brooks",
            "age": 59,
            "gender": "Female",
            "birth_date": "1967-07-30",
            "persona": "conflict_hba1c_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2018-10-12", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2019-01-20", "end_date": None, "dosage": "1000mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.2, "unit": "%", "date": "2026-09-12"},
                {"code": "33914-3", "name": "eGFR", "value": 69, "unit": "mL/min/1.73m2", "date": "2026-09-12"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1006",
            "name": "Omar Farooq",
            "age": 52,
            "gender": "Male",
            "birth_date": "1974-01-19",
            "persona": "structured_gap_fallback_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2020-04-21", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2020-05-02", "end_date": None, "dosage": "750mg ER", "status": "active"}],
            "labs": [
                # Missing HbA1c intentionally in Neo4j -> resolved via unstructured lab report
                {"code": "33914-3", "name": "eGFR", "value": 76, "unit": "mL/min/1.73m2", "date": "2026-11-29"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1007",
            "name": "Sofia Alvarez",
            "age": 34,
            "gender": "Female",
            "birth_date": "1992-06-08",
            "persona": "clear_exclusion_pregnancy_t2dm",
            "conditions": [
                {"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2022-02-11", "status": "active"},
                {"code": "Z33.1", "name": "Pregnancy", "diagnosed_date": "2026-10-05", "status": "active"},
            ],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2022-03-01", "end_date": None, "dosage": "500mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.0, "unit": "%", "date": "2026-11-15"},
                {"code": "33914-3", "name": "eGFR", "value": 98, "unit": "mL/min/1.73m2", "date": "2026-11-15"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1008",
            "name": "Liam O'Connor",
            "age": 63,
            "gender": "Male",
            "birth_date": "1963-12-01",
            "persona": "clear_exclusion_retinopathy_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2014-09-03", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2015-01-10", "end_date": None, "dosage": "1000mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 9.4, "unit": "%", "date": "2026-11-05"},
                {"code": "33914-3", "name": "eGFR", "value": 61, "unit": "mL/min/1.73m2", "date": "2026-11-05"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1009",
            "name": "Nadia Benali",
            "age": 56,
            "gender": "Female",
            "birth_date": "1970-03-27",
            "persona": "insufficient_data_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2021-11-14", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2022-01-04", "end_date": None, "dosage": "500mg QD", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.6, "unit": "%", "date": "2026-10-20"},
                {"code": "33914-3", "name": "eGFR", "value": 74, "unit": "mL/min/1.73m2", "date": "2026-10-20"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1010",
            "name": "Robert Kim",
            "age": 70,
            "gender": "Male",
            "birth_date": "1956-08-16",
            "persona": "conflict_heart_failure_t2dm",
            "conditions": [
                {"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2012-05-05", "status": "active"},
                {"code": "I50", "name": "Heart Failure", "diagnosed_date": "2020-02-11", "status": "active"},
            ],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2013-01-01", "end_date": None, "dosage": "850mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.3, "unit": "%", "date": "2026-11-11"},
                {"code": "33914-3", "name": "eGFR", "value": 52, "unit": "mL/min/1.73m2", "date": "2026-11-11"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1011",
            "name": "Grace Mensah",
            "age": 45,
            "gender": "Female",
            "birth_date": "1981-05-23",
            "persona": "ineligible_lab_t2dm",
            "conditions": [{"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2023-01-08", "status": "active"}],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2023-02-01", "end_date": None, "dosage": "500mg BID", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 6.4, "unit": "%", "date": "2026-11-30"},
                {"code": "33914-3", "name": "eGFR", "value": 92, "unit": "mL/min/1.73m2", "date": "2026-11-30"},
            ],
            "procedures": [],
        },
        {
            "patient_id": "PT-1012",
            "name": "Thomas Becker",
            "age": 50,
            "gender": "Male",
            "birth_date": "1976-10-09",
            "persona": "ineligible_low_egfr_t2dm",
            "conditions": [
                {"code": "E11", "name": "Type 2 Diabetes Mellitus", "diagnosed_date": "2018-06-11", "status": "active"},
                {"code": "N18", "name": "Chronic Kidney Disease", "diagnosed_date": "2024-03-04", "status": "active"},
            ],
            "medications": [{"code": "RX6809", "name": "Metformin", "start_date": "2018-07-01", "end_date": None, "dosage": "500mg QD", "status": "active"}],
            "labs": [
                {"code": "4548-4", "name": "HbA1c", "value": 8.9, "unit": "%", "date": "2026-11-22"},
                {"code": "33914-3", "name": "eGFR", "value": 34, "unit": "mL/min/1.73m2", "date": "2026-11-22"},
            ],
            "procedures": [],
        },
        # --- NSCLC Cohort (NCT06009876) ---
        {
            "patient_id": "PT-2001",
            "name": "Claire Dubois",
            "age": 64,
            "gender": "Female",
            "birth_date": "1962-02-28",
            "persona": "clean_eligible_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2026-08-14", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 78, "unit": "mL/min/1.73m2", "date": "2026-12-01"}],
            "procedures": [{"code": "71250", "name": "CT Chest", "date": "2026-11-28"}],
        },
        {
            "patient_id": "PT-2002",
            "name": "Kenji Takahashi",
            "age": 69,
            "gender": "Male",
            "birth_date": "1957-07-17",
            "persona": "clean_eligible_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2026-07-02", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 66, "unit": "mL/min/1.73m2", "date": "2026-11-27"}],
            "procedures": [{"code": "71250", "name": "CT Chest", "date": "2026-11-26"}],
        },
        {
            "patient_id": "PT-2003",
            "name": "Isabella Rossi",
            "age": 58,
            "gender": "Female",
            "birth_date": "1968-04-04",
            "persona": "clear_exclusion_brain_mets_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2026-05-19", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 82, "unit": "mL/min/1.73m2", "date": "2026-11-20"}],
            "procedures": [{"code": "71250", "name": "CT Chest", "date": "2026-11-19"}],
        },
        {
            "patient_id": "PT-2004",
            "name": "Samuel Wright",
            "age": 72,
            "gender": "Male",
            "birth_date": "1954-11-11",
            "persona": "clear_exclusion_prior_pembro_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2025-10-08", "status": "active"}],
            "medications": [{"code": "RX1547545", "name": "Pembrolizumab", "start_date": "2026-01-15", "end_date": "2026-06-30", "dosage": "200mg Q3W", "status": "completed"}],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 60, "unit": "mL/min/1.73m2", "date": "2026-11-25"}],
            "procedures": [{"code": "71250", "name": "CT Chest", "date": "2026-11-22"}],
        },
        {
            "patient_id": "PT-2005",
            "name": "Amira Haddad",
            "age": 62,
            "gender": "Female",
            "birth_date": "1964-09-05",
            "persona": "structured_gap_fallback_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2026-09-10", "status": "active"}],
            "medications": [],
            "labs": [],  # Missing eGFR intentionally in Neo4j
            "procedures": [{"code": "71250", "name": "CT Chest", "date": "2026-11-30"}],
        },
        {
            "patient_id": "PT-2006",
            "name": "Martin Novak",
            "age": 66,
            "gender": "Male",
            "birth_date": "1960-12-29",
            "persona": "insufficient_data_nsclc",
            "conditions": [{"code": "C34.9", "name": "Non-Small Cell Lung Cancer", "diagnosed_date": "2026-10-14", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 71, "unit": "mL/min/1.73m2", "date": "2026-11-28"}],
            "procedures": [],
        },
        # --- COVID-19 Cohort (NCT04280705) ---
        {
            "patient_id": "PT-3001",
            "name": "Lucas Moreau",
            "age": 49,
            "gender": "Male",
            "birth_date": "1977-03-14",
            "persona": "clean_eligible_covid",
            "conditions": [{"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-10", "status": "active"}],
            "medications": [{"code": "RX2284718", "name": "Remdesivir", "start_date": "2026-12-11", "end_date": None, "dosage": "100mg IV", "status": "active"}],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 85, "unit": "mL/min/1.73m2", "date": "2026-12-11"}],
            "procedures": [],
        },
        {
            "patient_id": "PT-3002",
            "name": "Mei Lin Zhou",
            "age": 55,
            "gender": "Female",
            "birth_date": "1971-06-21",
            "persona": "clean_eligible_covid",
            "conditions": [{"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-12", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 74, "unit": "mL/min/1.73m2", "date": "2026-12-12"}],
            "procedures": [],
        },
        {
            "patient_id": "PT-3003",
            "name": "Daniel Foster",
            "age": 68,
            "gender": "Male",
            "birth_date": "1958-08-03",
            "persona": "conflict_heart_failure_covid",
            "conditions": [{"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-09", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 56, "unit": "mL/min/1.73m2", "date": "2026-12-10"}],
            "procedures": [],
        },
        {
            "patient_id": "PT-3004",
            "name": "Sara Lindholm",
            "age": 31,
            "gender": "Female",
            "birth_date": "1995-01-30",
            "persona": "clear_exclusion_covid_pregnancy",
            "conditions": [
                {"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-14", "status": "active"},
                {"code": "Z33.1", "name": "Pregnancy", "diagnosed_date": "2026-08-20", "status": "active"},
            ],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 102, "unit": "mL/min/1.73m2", "date": "2026-12-14"}],
            "procedures": [],
        },
        {
            "patient_id": "PT-3005",
            "name": "Yusuf Demir",
            "age": 73,
            "gender": "Male",
            "birth_date": "1953-04-25",
            "persona": "structured_gap_fallback_covid",
            "conditions": [{"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-15", "status": "active"}],
            "medications": [],
            "labs": [],  # Missing eGFR intentionally in Neo4j
            "procedures": [],
        },
        {
            "patient_id": "PT-3006",
            "name": "Olivia Grant",
            "age": 42,
            "gender": "Female",
            "birth_date": "1984-07-09",
            "persona": "insufficient_data_covid",
            "conditions": [{"code": "U07.1", "name": "COVID-19", "diagnosed_date": "2026-12-16", "status": "active"}],
            "medications": [],
            "labs": [{"code": "33914-3", "name": "eGFR", "value": 91, "unit": "mL/min/1.73m2", "date": "2026-12-16"}],
            "procedures": [],
        },
    ]

    documents: List[Dict[str, str]] = [
        # PT-1001: Clean Eligible T2DM
        {"doc_id": "DOC-1001-A", "patient_id": "PT-1001", "doc_type": "clinical_note", "doc_date": "2026-11-18",
         "text": "Endocrinology progress note: Patient is doing well on Metformin 1000mg BID. Most recent HbA1c is 8.4%. ECOG performance status 0. No history of heart failure. Ophthalmologic exam shows no diabetic retinopathy. Negative pregnancy test."},
        # PT-1002: Clean Eligible T2DM
        {"doc_id": "DOC-1002-A", "patient_id": "PT-1002", "doc_type": "clinical_note", "doc_date": "2026-11-25",
         "text": "Internal medicine follow-up: Type 2 Diabetes Mellitus managed with Metformin 850mg BID. Lab narrative confirms HbA1c 9.1%. ECOG performance status 1. Denies heart failure symptoms. Retinal screen shows no diabetic retinopathy."},
        # PT-1003: Clean Eligible T2DM
        {"doc_id": "DOC-1003-A", "patient_id": "PT-1003", "doc_type": "clinical_note", "doc_date": "2026-12-01",
         "text": "Outpatient diabetes clinic: Stable Metformin regimen. HbA1c 7.9%. ECOG score 0. No heart failure history. No diabetic retinopathy. Urine pregnancy test negative."},
        # PT-1004: CONFLICT (Neo4j has NO Heart Failure, recent note reports Decompensated Heart Failure!)
        {"doc_id": "DOC-1004-A", "patient_id": "PT-1004", "doc_type": "discharge_summary", "doc_date": "2026-12-08",
         "text": "Hospital discharge summary: Admitted for worsening dyspnea and bilateral pedal edema. Assessment: acute decompensated heart failure (NYHA Class III), started on IV diuretics. Also has Type 2 Diabetes Mellitus on Metformin. HbA1c 8.8%. ECOG performance status 1. No diabetic retinopathy."},
        # PT-1005: CONFLICT (Neo4j HbA1c=8.2%, newer note reports HbA1c=11.4% outside [7.5, 10.5]!)
        {"doc_id": "DOC-1005-A", "patient_id": "PT-1005", "doc_type": "lab_report", "doc_date": "2026-12-10",
         "text": "Repeat point-of-care glycemic narrative: Uncontrolled hyperglycemia following dietary disruption. Repeat HbA1c measured at 11.4%, indicating poor control above prior baseline. ECOG performance status 0. No history of heart failure. No diabetic retinopathy."},
        # PT-1006: Structured-Gap Fallback (Missing HbA1c in Neo4j, present in note)
        {"doc_id": "DOC-1006-A", "patient_id": "PT-1006", "doc_type": "lab_report", "doc_date": "2026-11-29",
         "text": "External reference lab narrative: Glycated hemoglobin HbA1c is 8.7% from outside clinic blood draw. Patient remains on Metformin 750mg ER. ECOG performance status 0. No history of heart failure. No diabetic retinopathy."},
        # PT-1007: Excluded (Pregnancy)
        {"doc_id": "DOC-1007-A", "patient_id": "PT-1007", "doc_type": "clinical_note", "doc_date": "2026-11-15",
         "text": "OB/Endocrine note: Patient with T2DM, confirmed intrauterine pregnancy at 9 weeks gestation. HbA1c 8.0%. ECOG performance status 0. No heart failure. No diabetic retinopathy."},
        # PT-1008: Excluded (Proliferative diabetic retinopathy in note only)
        {"doc_id": "DOC-1008-A", "patient_id": "PT-1008", "doc_type": "clinical_note", "doc_date": "2026-11-20",
         "text": "Ophthalmology consultation: Dilated fundus exam reveals active proliferative diabetic retinopathy in both eyes requiring anti-VEGF therapy. ECOG performance status 1. No heart failure."},
        # PT-1009: Insufficient data (missing ECOG and retinopathy notes)
        {"doc_id": "DOC-1009-A", "patient_id": "PT-1009", "doc_type": "clinical_note", "doc_date": "2026-10-20",
         "text": "Brief refill note: Renewed Metformin 500mg QD. Patient reports feeling generally well."},
        # PT-1010: CONFLICT (Neo4j lists active Heart Failure I50, cardiology note explicitly denies heart failure!)
        {"doc_id": "DOC-1010-A", "patient_id": "PT-1010", "doc_type": "clinical_note", "doc_date": "2026-12-03",
         "text": "Cardiology review: Prior chart entry was made in error during ED triage. Echo shows preserved LVEF 62%. Patient has no history of heart failure and no dyspnea. HbA1c 8.3%. ECOG score 1. No diabetic retinopathy."},
        # PT-1011: Ineligible lab (HbA1c 6.4%)
        {"doc_id": "DOC-1011-A", "patient_id": "PT-1011", "doc_type": "clinical_note", "doc_date": "2026-11-30",
         "text": "Diabetes clinic: Well-controlled on Metformin. HbA1c 6.4%. ECOG 0. No heart failure. No diabetic retinopathy."},
        # PT-1012: Ineligible low eGFR (34)
        {"doc_id": "DOC-1012-A", "patient_id": "PT-1012", "doc_type": "clinical_note", "doc_date": "2026-11-22",
         "text": "Nephrology note: Stage 3b CKD with eGFR 34 mL/min/1.73m2. HbA1c 8.9%. ECOG 1. No heart failure. No diabetic retinopathy."},

        # PT-2001: Clean Eligible NSCLC
        {"doc_id": "DOC-2001-A", "patient_id": "PT-2001", "doc_type": "radiology_report", "doc_date": "2026-11-28",
         "text": "Chest CT with contrast: 3.2 cm right upper lobe mass representing a RECIST-measurable target lesion. Clear lung parenchyma otherwise, no interstitial lung disease or pulmonary fibrosis. Brain MRI shows no brain metastases."},
        {"doc_id": "DOC-2001-B", "patient_id": "PT-2001", "doc_type": "clinical_note", "doc_date": "2026-12-01",
         "text": "Oncology consult: Histologically confirmed Non-Small Cell Lung Cancer. ECOG performance status 1. No prior immunotherapy."},
        # PT-2002: Clean Eligible NSCLC
        {"doc_id": "DOC-2002-A", "patient_id": "PT-2002", "doc_type": "radiology_report", "doc_date": "2026-11-26",
         "text": "Chest CT: Left lower lobe primary lesion measuring 2.8 cm (measurable target lesion per RECIST 1.1). No evidence of ILD or fibrosis. No intracranial metastases on MRI."},
        {"doc_id": "DOC-2002-B", "patient_id": "PT-2002", "doc_type": "clinical_note", "doc_date": "2026-11-27",
         "text": "Oncology follow-up: ECOG score 0. Tolerating baseline supportive care."},
        # PT-2003: Excluded (Brain metastases)
        {"doc_id": "DOC-2003-A", "patient_id": "PT-2003", "doc_type": "radiology_report", "doc_date": "2026-11-19",
         "text": "Brain MRI with contrast: Two enhancing lesions in the left parietal lobe consistent with active brain metastases. Chest CT notes measurable target lesion, no interstitial lung disease."},
        {"doc_id": "DOC-2003-B", "patient_id": "PT-2003", "doc_type": "clinical_note", "doc_date": "2026-11-20",
         "text": "Oncology note: ECOG performance status 1."},
        # PT-2004: Excluded (Prior Pembrolizumab in Neo4j)
        {"doc_id": "DOC-2004-A", "patient_id": "PT-2004", "doc_type": "radiology_report", "doc_date": "2026-11-22",
         "text": "Chest CT: RECIST measurable target lesion 2.5 cm. No interstitial lung disease. No brain metastases."},
        {"doc_id": "DOC-2004-B", "patient_id": "PT-2004", "doc_type": "clinical_note", "doc_date": "2026-11-25",
         "text": "Oncology note: Previously received Pembrolizumab earlier this year. ECOG performance status 1."},
        # PT-2005: Structured-Gap Fallback (eGFR missing in Neo4j, documented in note)
        {"doc_id": "DOC-2005-A", "patient_id": "PT-2005", "doc_type": "radiology_report", "doc_date": "2026-11-30",
         "text": "Chest CT: 4.0 cm measurable target lesion in right hilum. No evidence of ILD. No brain metastases."},
        {"doc_id": "DOC-2005-B", "patient_id": "PT-2005", "doc_type": "lab_report", "doc_date": "2026-12-02",
         "text": "Outside chemistry panel: eGFR 68 mL/min/1.73m2. ECOG performance status 0."},
        # PT-2006: Insufficient data (missing imaging & ECOG)
        {"doc_id": "DOC-2006-A", "patient_id": "PT-2006", "doc_type": "clinical_note", "doc_date": "2026-11-28",
         "text": "Initial intake completed; staging scans pending external transfer."},

        # PT-3001: Clean Eligible COVID-19
        {"doc_id": "DOC-3001-A", "patient_id": "PT-3001", "doc_type": "clinical_note", "doc_date": "2026-12-11",
         "text": "Inpatient admission note: Laboratory PCR positive for SARS-CoV-2 / confirmed COVID-19 pneumonia. eGFR 85 mL/min/1.73m2. No history of heart failure. Not pregnant."},
        # PT-3002: Clean Eligible COVID-19
        {"doc_id": "DOC-3002-A", "patient_id": "PT-3002", "doc_type": "clinical_note", "doc_date": "2026-12-12",
         "text": "Inpatient admission note: Confirmed COVID-19 infection, PCR positive for SARS-CoV-2. eGFR 74 mL/min/1.73m2. Denies heart failure."},
        # PT-3003: CONFLICT (Neo4j has NO Heart Failure, admission note documents NYHA Class IV decompensated HF!)
        {"doc_id": "DOC-3003-A", "patient_id": "PT-3003", "doc_type": "discharge_summary", "doc_date": "2026-12-12",
         "text": "Cardiology consult during COVID-19 admission: Acute decompensated heart failure (NYHA Class IV) with elevated BNP and pulmonary congestion on chest CT. PCR positive for SARS-CoV-2."},
        # PT-3004: Excluded (Pregnancy)
        {"doc_id": "DOC-3004-A", "patient_id": "PT-3004", "doc_type": "clinical_note", "doc_date": "2026-12-14",
         "text": "Admission note: Confirmed COVID-19, patient is 16 weeks pregnant. No heart failure."},
        # PT-3005: Structured-Gap Fallback (eGFR missing in Neo4j)
        {"doc_id": "DOC-3005-A", "patient_id": "PT-3005", "doc_type": "lab_report", "doc_date": "2026-12-15",
         "text": "Hospital lab narrative: PCR positive for SARS-CoV-2. Renal function shows eGFR 61 mL/min/1.73m2. No history of heart failure."},
        # PT-3006: Insufficient data
        {"doc_id": "DOC-3006-A", "patient_id": "PT-3006", "doc_type": "clinical_note", "doc_date": "2026-12-16",
         "text": "ED triage note: Mild cough, awaiting additional clinical history and cardiology review."},
    ]

    return _enrich_patients(patients, rng), documents


def _enrich_patients(patients: List[Dict[str, Any]], rng: random.Random) -> List[Dict[str, Any]]:
    """Enrich every synthetic patient with FHIR-aligned clinical domains.

    Adds Demographics & Registration, Allergies & Intolerances, Vitals & Device Readings,
    Lab reference ranges & abnormal flags, Medication route/frequency/refills,
    Family & Social History, and Immunizations (CVX).
    """
    races = [
        "White / Non-Hispanic",
        "Black or African American",
        "Hispanic or Latino",
        "Asian",
        "Middle Eastern / North African",
        "Multiracial",
    ]
    insurances = ["Medicare Part B", "BlueCross PPO (Synthetic)", "Aetna Commercial (Synthetic)", "UnitedHealth HMO (Synthetic)", "Medicaid Managed Care"]
    cities = ["Boston, MA", "Chicago, IL", "Austin, TX", "Seattle, WA", "Atlanta, GA", "Denver, CO"]

    allergy_pool = [
        {"code": "RX7980", "substance": "Penicillin", "category": "drug", "reaction": "Urticaria / rash", "severity": "moderate", "status": "active"},
        {"code": "RX10831", "substance": "Sulfonamides", "category": "drug", "reaction": "Maculopapular rash", "severity": "mild", "status": "active"},
        {"code": "RX5640", "substance": "Ibuprofen (NSAID)", "category": "drug", "reaction": "GI upset / bronchospasm", "severity": "moderate", "status": "active"},
        {"code": "SN91935009", "substance": "Peanuts", "category": "food", "reaction": "Angioedema", "severity": "severe", "status": "active"},
        {"code": "SN300916003", "substance": "Latex", "category": "environmental", "reaction": "Contact dermatitis", "severity": "mild", "status": "active"},
    ]

    lab_refs = {
        "HbA1c": ("4.0 - 5.6 %", 4.0, 5.6),
        "eGFR": (">= 60 mL/min/1.73m2", 60.0, 150.0),
        "Creatinine": ("0.6 - 1.3 mg/dL", 0.6, 1.3),
    }

    for idx, p in enumerate(patients):
        pid_num = idx + 1
        has_t2dm = any(c["code"] == "E11" for c in p.get("conditions", []))
        has_nsclc = any(c["code"] == "C34.9" for c in p.get("conditions", []))
        has_covid = any(c["code"] == "U07.1" for c in p.get("conditions", []))

        # 1. Enriched Demographics & Registration (FHIR Patient)
        p.setdefault("mrn", f"MRN-{840000 + pid_num * 137}")
        p.setdefault("biological_sex", p["gender"])
        p.setdefault("gender_identity", p["gender"])
        p.setdefault("race_ethnicity", races[idx % len(races)])
        p.setdefault("insurance_type", insurances[idx % len(insurances)])
        p.setdefault("city_state", cities[idx % len(cities)])
        p.setdefault("phone_synthetic", f"(555) 01{pid_num:02d}-{1000 + pid_num * 29}")

        # 2. Enriched Medications (RxNorm route, frequency, refills)
        for med in p.get("medications", []):
            if med["name"] == "Metformin":
                med.setdefault("frequency", "Twice daily with meals")
                med.setdefault("route", "Oral")
                med.setdefault("refills", 3)
            elif med["name"] == "Pembrolizumab":
                med.setdefault("frequency", "Every 3 weeks")
                med.setdefault("route", "IV Infusion")
                med.setdefault("refills", 0)
            elif med["name"] == "Remdesivir":
                med.setdefault("frequency", "Once daily (5-day course)")
                med.setdefault("route", "IV Infusion")
                med.setdefault("refills", 0)
            else:
                med.setdefault("frequency", "Once daily")
                med.setdefault("route", "Oral")
                med.setdefault("refills", 2)

        # 3. Enriched Labs (reference ranges + abnormal flags)
        for lab in p.get("labs", []):
            ref = lab_refs.get(lab["name"])
            if ref:
                lab.setdefault("reference_range", ref[0])
                val = float(lab["value"])
                if val < ref[1]:
                    lab.setdefault("abnormal_flag", "LOW")
                elif val > ref[2]:
                    lab.setdefault("abnormal_flag", "HIGH")
                else:
                    lab.setdefault("abnormal_flag", "NORMAL")
            else:
                lab.setdefault("reference_range", "See lab report")
                lab.setdefault("abnormal_flag", "NORMAL")

        # Add baseline CBC/hepatic chemistry panel for richer clinical realism
        if has_nsclc and not any(l["name"] == "ANC" for l in p["labs"]):
            p["labs"].append({"code": "751-8", "name": "ANC", "value": round(rng.uniform(2.1, 6.2), 1), "unit": "x10^9/L", "date": "2026-11-28", "reference_range": "1.5 - 8.0 x10^9/L", "abnormal_flag": "NORMAL"})
            p["labs"].append({"code": "777-3", "name": "Platelets", "value": rng.randint(155, 340), "unit": "x10^9/L", "date": "2026-11-28", "reference_range": "150 - 400 x10^9/L", "abnormal_flag": "NORMAL"})
            p["labs"].append({"code": "718-7", "name": "Hemoglobin", "value": round(rng.uniform(10.8, 14.5), 1), "unit": "g/dL", "date": "2026-11-28", "reference_range": "12.0 - 16.5 g/dL", "abnormal_flag": "NORMAL"})
        elif has_t2dm and not any(l["name"] == "Creatinine" for l in p["labs"]):
            creat = round(rng.uniform(0.7, 1.2), 2)
            p["labs"].append({"code": "2160-0", "name": "Creatinine", "value": creat, "unit": "mg/dL", "date": "2026-11-20", "reference_range": "0.6 - 1.3 mg/dL", "abnormal_flag": "NORMAL"})

        # 4. Allergies & Intolerances (AllergyIntolerance)
        if idx % 3 == 0:
            p["allergies"] = []  # NKDA
        elif idx % 3 == 1:
            p["allergies"] = [allergy_pool[idx % len(allergy_pool)]]
        else:
            p["allergies"] = [allergy_pool[idx % len(allergy_pool)], allergy_pool[(idx + 2) % len(allergy_pool)]]

        # 5. Vitals & Device Readings (LOINC Observations)
        height_cm = rng.randint(156, 188)
        weight_kg = round(rng.uniform(62, 104), 1)
        bmi = round(weight_kg / ((height_cm / 100) ** 2), 1)
        sys_bp = rng.randint(114, 148)
        dia_bp = rng.randint(68, 92)
        p["vitals"] = {
            "date": "2026-12-01",
            "bp_systolic": sys_bp,
            "bp_diastolic": dia_bp,
            "bp_unit": "mmHg",
            "heart_rate": rng.randint(64, 96),
            "temperature_c": round(rng.uniform(36.3, 37.9 if has_covid else 37.1), 1),
            "spo2_pct": rng.randint(91, 96) if has_covid else rng.randint(96, 100),
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "bmi": bmi,
            "ecg_summary": "Normal sinus rhythm, QTc 422 ms" if idx % 4 != 3 else "Sinus tachycardia, mild LVH pattern",
        }

        # 6. Clinical Histories (Family & Social History)
        if has_nsclc:
            p["social_history"] = {"smoking_status": "Former smoker", "pack_years": rng.randint(15, 42), "alcohol_use": "Occasional"}
            p["family_history"] = [
                {"relation": "Father", "condition": "Lung Cancer", "age_of_onset": 64},
                {"relation": "Mother", "condition": "Hypertension", "age_of_onset": 58},
            ]
        elif has_t2dm:
            p["social_history"] = {"smoking_status": "Never smoker" if idx % 2 == 0 else "Former smoker", "pack_years": 0 if idx % 2 == 0 else rng.randint(5, 18), "alcohol_use": "None" if idx % 3 == 0 else "Social"}
            p["family_history"] = [
                {"relation": "Mother", "condition": "Type 2 Diabetes Mellitus", "age_of_onset": 52},
                {"relation": "Brother", "condition": "Coronary Artery Disease", "age_of_onset": 59},
            ]
        else:
            p["social_history"] = {"smoking_status": "Never smoker", "pack_years": 0, "alcohol_use": "Social"}
            p["family_history"] = [
                {"relation": "Father", "condition": "Hypertension", "age_of_onset": 60},
            ]

        # 7. Immunizations (CVX codes)
        p["immunizations"] = [
            {"cvx_code": "141", "vaccine": "Influenza (IIV)", "date": "2026-10-05", "status": "completed"},
            {"cvx_code": "207", "vaccine": "SARS-CoV-2 mRNA", "date": "2025-11-12", "status": "completed"},
        ]
        if p["age"] >= 50:
            p["immunizations"].append({"cvx_code": "187", "vaccine": "Zoster Recombinant (Shingrix)", "date": "2024-05-19", "status": "completed"})

    return patients


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    patients, documents = build_synthetic_dataset(seed=42)
    with (OUTPUT_DIR / "patients.json").open("w", encoding="utf-8") as fh:
        json.dump(patients, fh, indent=2)
    with (OUTPUT_DIR / "documents.json").open("w", encoding="utf-8") as fh:
        json.dump(documents, fh, indent=2)
    print(f"Generated {len(patients)} synthetic patients and {len(documents)} clinical documents in {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
