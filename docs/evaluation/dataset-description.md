# Synthetic Evaluation Dataset Description (TM-08)

## Overview
`data/evaluation/ground_truth_labels.json` provides **24 independently labelled `(trial_id, patient_id, entity)` ground-truth pairs** across two benchmark trials (`NCT05123456` T2DM and `NCT06009876` NSCLC) used to evaluate the hybrid neuro-symbolic pipeline reproducibly.

## Case Taxonomy
| Case Type | Purpose | Examples |
| --- | --- | --- |
| `positive` | Criterion cleanly satisfied from structured or unstructured source | `PT-1001` HbA1c 8.4%, `PT-2001` RECIST lesion |
| `negative` | Criterion explicitly not satisfied | `PT-1011` HbA1c 6.4%, `PT-1012` eGFR 34 |
| `positive_exclusion` | Exclusion condition present (patient should be excluded) | `PT-1007` Pregnancy, `PT-2003` Brain Metastases |
| `missing_structured_recovered` | Missing in Neo4j, recovered via patient-scoped Milvus RAG | `PT-1006` external lab HbA1c 8.7% |
| `recovered_exclusion` | Absent structured edge, exclusion found in discharge summary | `PT-1004` NYHA Class III decompensated HF |
| `contradictory` | Direct disagreement between structured chart and newer note | `PT-1005` HbA1c 8.2% vs 11.4%, `PT-1010` HF chart vs note |
| `missing_both` | Neither Neo4j nor Milvus contains evidence | `PT-1009` ECOG & retinopathy |

## Clean-Room Assurance
All records and labels are 100% synthetic and contain zero real Protected Health Information (PHI).
