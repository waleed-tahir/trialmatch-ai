# ADR-002: Graph Database (Neo4j) for Structured Clinical Data

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Patient eligibility screening traverses connected clinical entities: `Patient → HAS_CONDITION → Condition`, `TAKES_MEDICATION → Medication`, `HAS_LAB → LabResult`, `HAD_PROCEDURE → Procedure`, `HAS_ALLERGY → Allergy`, `RECEIVED_IMMUNIZATION → Immunization`, and `HAS_VITALS → VitalSnapshot`.

## Alternatives Considered
1. **Relational Postgres / SQL** — mature and widely supported, strong ACID guarantees, but deeply nested multi-hop exclusions and schema evolution require complex joins.
2. **Document Store (MongoDB)** — easy ingestion of FHIR JSON, weaker cross-entity relationship querying and indexing.
3. **Neo4j 5.x (Chosen)** — expressive pattern matching (`EXISTS { MATCH ... }`), parameterized Cypher safety, intuitive clinician/engineer schema visualization via Neo4j Browser (`:7474`), and direct alignment with FHIR entity graphs.

## Decision
Use Neo4j 5.18 Community with APOC enabled in Docker Compose, backed by a declarative `Neo4jSchemaRegistry` and an adapter interface (`GraphAdapter`) enabling fast in-memory conformance testing.

## Trade-offs & Consequences
- **Pros:** Natural clinical graph modeling, readable Cypher audit trails, strong relationship traversal.
- **Cons:** Additional JVM operational overhead compared to Postgres; requires strict Cypher parameter validation and adapter parity tests (`TM-06`, `TM-07`).
