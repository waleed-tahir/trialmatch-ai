"""TM-08 & TM-09: Ground-truth dataset validation and real benchmark runner tests."""

import json
from pathlib import Path

from scripts.run_evaluation import CLASSES, LABELS_PATH, run_benchmark


def test_ground_truth_dataset_is_valid():
    payload = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    assert payload["dataset_version"]
    labels = payload["labels"]
    assert len(labels) >= 20
    case_types = {l["case_type"] for l in labels}
    assert "positive" in case_types
    assert "negative" in case_types
    assert "contradictory" in case_types
    assert "missing_both" in case_types
    for item in labels:
        assert item["expected_status"] in CLASSES


def test_benchmark_runner_computes_real_metrics():
    summary = run_benchmark()
    assert summary["total_cases"] >= 20
    assert 0.0 <= summary["accuracy"] <= 1.0
    assert 0.0 <= summary["macro_f1"] <= 1.0
    assert summary["conflict_detection_recall"] >= 0.5
    assert summary["structured_gap_recovery_rate"] >= 0.5
    assert set(summary["confusion_matrix"].keys()) == set(CLASSES)
