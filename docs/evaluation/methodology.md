# Evaluation Methodology & Confidence Interpretation (TM-09, TM-10)

## Reproducible Benchmark Execution
Run the end-to-end labelled evaluation against the pipeline with:

```bash
python scripts/run_evaluation.py
```

Outputs:
- `docs/evaluation/benchmark-results.md` — human-readable Markdown report with per-class precision/recall/F1 and confusion matrix.
- `frontend/public/demo-data/eval_results.json` — machine-readable JSON consumed by the Admin **Evals & Logs** dashboard.

## Metrics Computed
- **Per-Class Precision, Recall, and F1** for `MATCH`, `NO_MATCH`, `INSUFFICIENT_DATA`, and `CONFLICT`.
- **Macro-F1** and **Overall Exact-Match Accuracy** across all labelled `(trial_id, patient_id, entity)` pairs.
- **Conflict Detection Recall** — fraction of labelled `contradictory` pairs correctly flagged as `CONFLICT`.
- **Structured-Gap Recovery Rate** — fraction of `missing_structured_recovered` pairs resolved accurately via patient-scoped RAG.
- **Full Confusion Matrix** (`expected` rows × `predicted` columns).

## Confidence Score Interpretation (TM-10)
The `confidence` field returned by unstructured verifiers (range `[0.0, 1.0]`) represents an **uncalibrated heuristic evidence-strength score**, **NOT** a calibrated statistical probability of true clinical eligibility.

- It must **not** be interpreted as *"91% chance the patient is truly eligible."*
- Production deployment requiring probabilistic decision thresholds would need held-out clinical validation and post-hoc calibration (e.g., Platt scaling or isotonic regression) verified via Brier score and reliability diagrams.
