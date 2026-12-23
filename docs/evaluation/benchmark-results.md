# Benchmark Results (TM-09)

- **Dataset version:** `1.0.0`
- **Generated at (UTC):** `2026-12-23T03:08:02.597548+00:00`
- **Total labelled pairs:** `24`
- **Exact-match accuracy:** `87.5%` (21/24)
- **Macro-F1:** `0.858`
- **Conflict detection recall:** `50.0%` (1/2)
- **Structured-gap recovery rate:** `100.0%` (1/1)

> **Note (TM-10):** `confidence` scores are uncalibrated heuristic evidence-strength indicators, not probabilities.

## Per-Class Metrics

| Class | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| `MATCH` | 1.000 | 0.933 | 0.966 | 15 |
| `NO_MATCH` | 0.800 | 0.800 | 0.800 | 5 |
| `INSUFFICIENT_DATA` | 1.000 | 1.000 | 1.000 | 2 |
| `CONFLICT` | 1.000 | 0.500 | 0.667 | 2 |

## Confusion Matrix (expected rows x predicted cols)

| Expected \ Predicted | MATCH | NO_MATCH | INSUFFICIENT_DATA | CONFLICT | MISSING |
| --- | ---: | ---: | ---: | ---: | ---: |
| `MATCH` | 14 | 0 | 0 | 0 | 1 |
| `NO_MATCH` | 0 | 4 | 0 | 0 | 1 |
| `INSUFFICIENT_DATA` | 0 | 0 | 2 | 0 | 0 |
| `CONFLICT` | 0 | 1 | 0 | 1 | 0 |

## Mismatches

- `NCT05123456` / `PT-1010` / **Heart Failure**: expected `CONFLICT`, got `NO_MATCH`
- `NCT06009876` / `PT-2001` / **Brain Metastases**: expected `NO_MATCH`, got `MISSING_CRITERION`
- `NCT06009876` / `PT-2003` / **Brain Metastases**: expected `MATCH`, got `MISSING_CRITERION`
