# Limitations & Enterprise Production Architecture (TM-22)

This repository is a **clean-room, open-source portfolio demonstration** using 100% synthetic EHR data and public ClinicalTrials.gov protocols. It is **not** a certified medical device, does not store real Protected Health Information (PHI), and makes no regulatory compliance claims.

## What This Demo Intentionally Omits vs. Enterprise Production

| Area | Portfolio Demo Implementation | Enterprise Production Requirement |
| --- | --- | --- |
| **Regulatory & Clinical Governance** | Research/demo decision support with synthetic data. | FDA SaMD / EU MDR assessment, IRB approval, clinical validation studies, formal physician sign-off workflow. |
| **Identity & Access Management** | Lightweight demo RBAC via `X-Demo-Role` header (`TM-15`). | OIDC/SAML2 SSO, MFA, fine-grained site/protocol ABAC, short-lived signed JWTs. |
| **Audit Logging** | In-memory `decision_trace` & `PipelineTrace` returned in API payloads. | Immutable WORM audit logs (e.g., encrypted append-only storage) recording actor, timestamp, query, model version, and adjudication. |
| **Data Privacy & De-Identification** | Synthetic dataset (`PT-1001`..`PT-3006`). | Automated PHI de-identification, encryption in transit (mTLS) and at rest (KMS/HSM), tenant-level VPC/key isolation, BAAs. |
| **Medical Ontology Normalization** | Curated declarative `Neo4jSchemaRegistry` subset. | Enterprise terminology server integrating full UMLS, SNOMED CT, ICD-10-CM, RxNorm, LOINC, and CPT hierarchies with synonym expansion. |
| **Prompt Injection & Safety** | Schema-constrained prompts + verbatim quote verification (`TM-12`). | Dedicated prompt-injection classifier, DLP output scanning, and strict sandboxing of untrusted EHR text. |
| **Evaluation & Calibration** | 24-pair labelled synthetic benchmark (`accuracy=87.5%`, `macro_f1=0.858`). | Multi-site blinded clinician-adjudicated test sets (1,000+ pairs), confidence calibration (Platt/isotonic + reliability diagrams), continuous drift monitoring. |
| **Infrastructure & HA** | Single-container Neo4j + single-container Milvus embedded mode. | Multi-AZ HA Neo4j cluster, distributed Milvus with external etcd + object storage (S3), queue-backed async workers, OpenTelemetry tracing. |

## Clean-Room Attribution
This independent implementation contains zero proprietary source code, internal schemas, logos, or patient data from any employer.
