"""Generate realistic, text-based synthetic clinical PDF reports from generated documents.

Each document in `data/generated/documents.json` is rendered as a clean clinical PDF:
    data/generated/pdfs/<doc_id>.pdf
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.generate_synthetic_data import OUTPUT_DIR, build_synthetic_dataset  # noqa: E402

PDF_DIR = OUTPUT_DIR / "pdfs"

DOC_TYPE_LABELS = {
    "clinical_note": "Clinical Progress Note",
    "radiology_report": "Radiology & Imaging Report",
    "lab_report": "Laboratory Narrative Report",
    "discharge_summary": "Hospital Discharge Summary",
}


def _safe_latin1(text: str) -> str:
    """Ensure built-in Helvetica font handles Unicode dashes/symbols cleanly."""
    replacements = {
        "\u2013": "-",
        "\u2014": "--",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2265": ">=",
        "\u2264": "<=",
        "\u00b5": "u",
        "\u02c3": ">",
        "\u02c2": "<",
        "\u2022": "-",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_pdfs() -> int:
    from fpdf import FPDF  # type: ignore

    patients_path = OUTPUT_DIR / "patients.json"
    docs_path = OUTPUT_DIR / "documents.json"
    if patients_path.exists() and docs_path.exists():
        patients = json.loads(patients_path.read_text(encoding="utf-8"))
        documents = json.loads(docs_path.read_text(encoding="utf-8"))
    else:
        patients, documents = build_synthetic_dataset(seed=42)

    patient_map = {p["patient_id"]: p for p in patients}
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    count = 0
    for doc in documents:
        doc_id = doc["doc_id"]
        pid = doc["patient_id"]
        pt = patient_map.get(pid, {"name": pid, "age": "?", "gender": "Unknown", "birth_date": "N/A"})
        doc_label = DOC_TYPE_LABELS.get(doc["doc_type"], doc["doc_type"].replace("_", " ").title())

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=18)
        pdf.add_page()

        # Clinical header bar (#0088CA)
        pdf.set_fill_color(0, 136, 202)
        pdf.rect(0, 0, 210, 26, "F")
        pdf.set_xy(14, 7)
        pdf.set_font("Helvetica", "B", 15)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 7, "TrialMatch Clinical  |  Synthetic Medical Record", new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(14)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.cell(0, 5, _safe_latin1(f"{doc_label}   -   Document ID: {doc_id}"))

        # Patient demographics card
        pdf.set_xy(14, 34)
        pdf.set_fill_color(245, 248, 250)
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(14, 34, 182, 24, "DF")

        pdf.set_text_color(51, 51, 51)
        pdf.set_xy(18, 38)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(92, 6, _safe_latin1(f"Patient: {pt.get('name', pid)} ({pid})"))
        pdf.cell(80, 6, _safe_latin1(f"Document Date: {doc['doc_date']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(18)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(92, 107, 115)
        pdf.cell(92, 6, _safe_latin1(f"Age / Sex: {pt.get('age')} y / {pt.get('gender')}   DOB: {pt.get('birth_date', 'N/A')}"))
        pdf.cell(80, 6, _safe_latin1(f"Record Type: {doc_label}"))

        # Narrative body
        pdf.set_xy(14, 68)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(0, 107, 161)
        pdf.cell(0, 7, "Clinical Narrative & Findings", new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(0, 136, 202)
        pdf.line(14, pdf.get_y(), 196, pdf.get_y())
        pdf.ln(5)

        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(51, 51, 51)
        pdf.multi_cell(182, 7, _safe_latin1(doc["text"]))

        # Structured summary section if patient has Neo4j entries
        pdf.ln(8)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(0, 107, 161)
        pdf.cell(0, 6, "Chart Snapshot at Time of Report (Synthetic Reference)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(226, 232, 240)
        pdf.line(14, pdf.get_y(), 196, pdf.get_y())
        pdf.ln(3)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(51, 51, 51)

        conds = ", ".join(f"{c['name']} ({c['code']})" for c in pt.get("conditions", [])) or "None recorded"
        meds = ", ".join(f"{m['name']} {m.get('dosage', '')} {m.get('route', '')}".strip() for m in pt.get("medications", [])) or "None recorded"
        labs = ", ".join(f"{l['name']} {l['value']} {l.get('unit', '')} [{l.get('abnormal_flag', 'NORMAL')}]".strip() for l in pt.get("labs", [])) or "None recorded"
        allergies = ", ".join(f"{a['substance']} ({a.get('severity', 'moderate')} - {a.get('reaction', '')})" for a in pt.get("allergies", [])) or "NKDA (No Known Drug Allergies)"
        vt = pt.get("vitals") or {}
        vitals_str = (
            f"BP {vt.get('bp_systolic')}/{vt.get('bp_diastolic')} mmHg, HR {vt.get('heart_rate')} bpm, "
            f"BMI {vt.get('bmi')}, SpO2 {vt.get('spo2_pct')}%, Temp {vt.get('temperature_c')} C | ECG: {vt.get('ecg_summary', 'N/A')}"
            if vt else "Not recorded"
        )
        sh = pt.get("social_history") or {}
        soc_str = f"Smoking: {sh.get('smoking_status', 'Unknown')} ({sh.get('pack_years', 0)} pack-yrs), Alcohol: {sh.get('alcohol_use', 'Unknown')}"
        fh = ", ".join(f"{f['relation']}: {f['condition']} (onset {f.get('age_of_onset', '?')}y)" for f in pt.get("family_history", [])) or "None recorded"
        imm = ", ".join(f"{im['vaccine']} (CVX {im['cvx_code']}, {im['date']})" for im in pt.get("immunizations", [])) or "None recorded"
        pdf.multi_cell(
            182,
            5.5,
            _safe_latin1(
                f"MRN: {pt.get('mrn', 'N/A')} | Race/Ethnicity: {pt.get('race_ethnicity', 'N/A')} | Insurance: {pt.get('insurance_type', 'N/A')}\n"
                f"Active Conditions: {conds}\n"
                f"Medications: {meds}\n"
                f"Allergies: {allergies}\n"
                f"Vitals & Device: {vitals_str}\n"
                f"Recent Labs: {labs}\n"
                f"Social History: {soc_str}\n"
                f"Family History: {fh}\n"
                f"Immunizations: {imm}"
            ),
        )

        # Footer disclaimer
        pdf.set_y(-18)
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(
            0,
            6,
            "SYNTHETIC DEMO RECORD - Generated for open-source clinical trial matching evaluation. Contains zero real PHI.",
            align="C",
        )

        out_path = PDF_DIR / f"{doc_id}.pdf"
        pdf.output(str(out_path))
        count += 1

    print(f"Generated {count} synthetic clinical PDF reports in {PDF_DIR}")
    return count


if __name__ == "__main__":
    generate_pdfs()
