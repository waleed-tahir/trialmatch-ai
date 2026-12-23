"""Reproducible evaluation runner computing real metrics against ground_truth_labels.json (TM-09)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifier.rule_classifier import RuleBasedCriteriaClassifier  # noqa: E402
from core.config import DeploymentMode, Settings  # noqa: E402
from criteria_parser.criteria_parser import CriteriaParser  # noqa: E402
from cypher_builder.compiler import CypherQueryBuilder  # noqa: E402
from ingestion.clinicaltrials_client import list_demo_trials  # noqa: E402
from llm_providers.mock import MockEmbeddingProvider, MockLLMProvider  # noqa: E402
from rag_milvus.chunker import chunk_clinical_document  # noqa: E402
from rag_milvus.store import InMemoryVectorStore  # noqa: E402
from rag_milvus.verifier import UnstructuredRAGVerifier  # noqa: E402
from reconciliation.engine import HybridMatchingEngine  # noqa: E402
from reconciliation.neo4j_adapter import InMemoryGraphAdapter  # noqa: E402
from scripts.generate_synthetic_data import build_synthetic_dataset  # noqa: E402

LABELS_PATH = ROOT / "data" / "evaluation" / "ground_truth_labels.json"
OUT_MD = ROOT / "docs" / "evaluation" / "benchmark-results.md"
OUT_JSON = ROOT / "frontend" / "public" / "demo-data" / "eval_results.json"
CLASSES = ["MATCH", "NO_MATCH", "INSUFFICIENT_DATA", "CONFLICT"]
PRED_COLS = CLASSES + ["MISSING"]


def run_benchmark() -> Dict[str, object]:
    payload = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    labels: List[Dict[str, str]] = payload["labels"]

    patients, documents = build_synthetic_dataset(seed=42)
    embedder = MockEmbeddingProvider(dimension=384)
    llm = MockLLMProvider()
    vec = InMemoryVectorStore(embedder=embedder)
    for d in documents:
        vec.upsert_chunks(chunk_clinical_document(d))

    cfg = Settings(deployment_mode=DeploymentMode.SOVEREIGN, llm_provider="mock", embedding_provider="mock")
    engine = HybridMatchingEngine(
        parser=CriteriaParser(llm_provider=llm),
        classifier=RuleBasedCriteriaClassifier(),
        cypher_builder=CypherQueryBuilder(),
        graph_adapter=InMemoryGraphAdapter(patients=patients),
        rag_verifier=UnstructuredRAGVerifier(vector_store=vec, llm_provider=llm, top_k=4),
        settings=cfg,
    )

    trials_by_id = {t.nct_id: t for t in list_demo_trials()}
    trial_results = {}
    for tid in sorted({l["trial_id"] for l in labels}):
        trial_results[tid] = engine.run(trials_by_id[tid], force_fallback=True)

    confusion: Dict[str, Dict[str, int]] = {c: {p: 0 for p in PRED_COLS} for c in CLASSES}
    rows = []
    exact = 0
    conflict_total = 0
    conflict_hit = 0
    gap_total = 0
    gap_hit = 0

    for item in labels:
        tid, pid, entity, expected = item["trial_id"], item["patient_id"], item["entity"], item["expected_status"]
        res = trial_results[tid]
        pt = next((p for p in res.patients if p.patient_id == pid), None)
        pred = "MISSING_PATIENT"
        if pt is not None:
            cr = next((c for c in pt.criteria_results if c.entity.lower() == entity.lower()), None)
            pred = cr.status.value if cr is not None else "MISSING_CRITERION"

        ok = pred == expected
        if ok:
            exact += 1
        if expected in confusion:
            col = pred if pred in CLASSES else "MISSING"
            confusion[expected][col] += 1
        if item["case_type"] == "contradictory":
            conflict_total += 1
            if ok:
                conflict_hit += 1
        if item["case_type"] == "missing_structured_recovered":
            gap_total += 1
            if ok:
                gap_hit += 1

        rows.append({**item, "predicted_status": pred, "correct": ok})

    per_class = {}
    f1s = []
    for cls in CLASSES:
        tp = confusion[cls][cls]
        fp = sum(confusion[other][cls] for other in CLASSES if other != cls)
        fn = sum(confusion[cls][other] for other in PRED_COLS if other != cls)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        support = sum(confusion[cls].values())
        per_class[cls] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "support": support,
        }
        if support > 0:
            f1s.append(f1)

    total = len(labels)
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0
    summary = {
        "dataset_version": payload["dataset_version"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": total,
        "exact_match": exact,
        "accuracy": round(exact / total, 4) if total else 0.0,
        "macro_f1": round(macro_f1, 4),
        "conflict_detection_recall": round(conflict_hit / conflict_total, 4) if conflict_total else 0.0,
        "structured_gap_recovery_rate": round(gap_hit / gap_total, 4) if gap_total else 0.0,
        "per_class": per_class,
        "confusion_matrix": confusion,
        "cases": rows,
        "confidence_note": "Confidence values are uncalibrated heuristic evidence-strength scores, not statistical probabilities.",
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# Benchmark Results (TM-09)",
        "",
        f"- **Dataset version:** `{summary['dataset_version']}`",
        f"- **Generated at (UTC):** `{summary['generated_at']}`",
        f"- **Total labelled pairs:** `{total}`",
        f"- **Exact-match accuracy:** `{summary['accuracy'] * 100:.1f}%` ({exact}/{total})",
        f"- **Macro-F1:** `{summary['macro_f1']:.3f}`",
        f"- **Conflict detection recall:** `{summary['conflict_detection_recall'] * 100:.1f}%` ({conflict_hit}/{conflict_total})",
        f"- **Structured-gap recovery rate:** `{summary['structured_gap_recovery_rate'] * 100:.1f}%` ({gap_hit}/{gap_total})",
        "",
        "> **Note (TM-10):** `confidence` scores are uncalibrated heuristic evidence-strength indicators, not probabilities.",
        "",
        "## Per-Class Metrics",
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for cls in CLASSES:
        m = per_class[cls]
        md_lines.append(f"| `{cls}` | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['support']} |")

    md_lines.extend(["", "## Confusion Matrix (expected rows x predicted cols)", "", "| Expected \\ Predicted | " + " | ".join(PRED_COLS) + " |", "| --- | " + " | ".join("---:" for _ in PRED_COLS) + " |"])
    for exp in CLASSES:
        vals = " | ".join(str(confusion[exp][p]) for p in PRED_COLS)
        md_lines.append(f"| `{exp}` | {vals} |")

    mismatches = [r for r in rows if not r["correct"]]
    if mismatches:
        md_lines.extend(["", "## Mismatches", ""])
        for m in mismatches:
            md_lines.append(f"- `{m['trial_id']}` / `{m['patient_id']}` / **{m['entity']}**: expected `{m['expected_status']}`, got `{m['predicted_status']}`")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Benchmark complete: accuracy={summary['accuracy']*100:.1f}%, macro_f1={summary['macro_f1']:.3f}, conflicts={conflict_hit}/{conflict_total}")
    return summary


if __name__ == "__main__":
    run_benchmark()
