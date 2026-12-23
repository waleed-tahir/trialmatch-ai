"""Option-B Hybrid Executor & Cross-Source Reconciliation Engine.

Flow:
  1. Primary Path: Combined parameterized Cypher query (BASE_PRESCREEN + STRUCTURED).
     If it succeeds AND returns >= 1 patient -> shortlist those patients.
  2. Fallback Path (Option B): Triggered if combined Cypher fails OR returns 0 patients.
     - Step 2a: Relaxed Base Pre-Screening Cypher query (BASE_PRESCREEN only).
     - Step 2b: Individual atomic parameterized Cypher queries for remaining STRUCTURED criteria
                scoped strictly to `WHERE p.patient_id IN $patient_ids`.
     - Step 2c: Any atomic query that fails or returns 0 patients is escalated to Unstructured RAG.
  3. Unstructured Evaluation: Programmatic JSON->NLP + patient-scoped Milvus RAG + LLM verification
     for all UNSTRUCTURED criteria AND escalated criteria.
  4. Reconciliation: Cross-check structured Neo4j vs. unstructured Milvus evidence per
     (patient_id, criterion_id), flagging direct contradictions as `CONFLICT`.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.config import Settings, get_settings
from core.models import (
    ClassifiedCriterion,
    CriterionStatus,
    CriterionType,
    DecisionTraceStep,
    EligibilityImpact,
    EvidenceState,
    ExecutionPath,
    OverallEligibility,
    PatientMatchResult,
    PipelineResult,
    PipelineTrace,
    ReconciledCriterion,
    RoutingTag,
    StructuredEvidence,
    TrialMetadata,
    UnstructuredEvidence,
)
from cypher_builder.compiler import CypherQueryBuilder
from nlp_serializer.serializer import serialize_criterion_to_nlp
from criteria_parser.criteria_parser import CriteriaParser
from rag_milvus.verifier import UnstructuredRAGVerifier
from reconciliation.neo4j_adapter import GraphAdapter

# Entities where unstructured clinical notes/imaging should always be cross-checked
# against structured Neo4j data to catch documentation discrepancies (CONFLICT).
CROSS_CHECK_ENTITIES = {"heart failure", "hba1c", "egfr", "pregnancy", "covid-19"}


def _compute_impact(criterion_type: CriterionType, status: CriterionStatus) -> EligibilityImpact:
    if status == CriterionStatus.CONFLICT:
        return EligibilityImpact.NEEDS_REVIEW
    if status == CriterionStatus.INSUFFICIENT_DATA:
        return EligibilityImpact.UNKNOWN
    if criterion_type == CriterionType.INCLUSION:
        return EligibilityImpact.SATISFIED if status == CriterionStatus.MATCH else EligibilityImpact.NOT_MET
    # EXCLUSION: matching the condition means the patient is excluded/disqualified
    return EligibilityImpact.EXCLUDED if status == CriterionStatus.MATCH else EligibilityImpact.CLEARED


def _compute_overall(criteria: List[ReconciledCriterion]) -> Tuple[OverallEligibility, int, int, int, int, int, int]:
    inc_total = sum(1 for c in criteria if c.type == CriterionType.INCLUSION)
    inc_matched = sum(1 for c in criteria if c.type == CriterionType.INCLUSION and c.status == CriterionStatus.MATCH)
    exc_total = sum(1 for c in criteria if c.type == CriterionType.EXCLUSION)
    exc_triggered = sum(1 for c in criteria if c.type == CriterionType.EXCLUSION and c.status == CriterionStatus.MATCH)
    conflicts = sum(1 for c in criteria if c.status == CriterionStatus.CONFLICT)
    insufficient = sum(1 for c in criteria if c.status == CriterionStatus.INSUFFICIENT_DATA)

    if conflicts > 0:
        overall = OverallEligibility.NEEDS_REVIEW
    elif exc_triggered > 0:
        overall = OverallEligibility.EXCLUDED
    elif any(c.type == CriterionType.INCLUSION and c.status == CriterionStatus.NO_MATCH for c in criteria):
        overall = OverallEligibility.INELIGIBLE
    elif insufficient > 0:
        overall = OverallEligibility.INSUFFICIENT_DATA
    else:
        overall = OverallEligibility.ELIGIBLE

    return overall, inc_matched, inc_total, exc_triggered, exc_total, conflicts, insufficient


class HybridMatchingEngine:
    """Orchestrates Stages 2-5 with full clinician auditability."""

    def __init__(
        self,
        parser: CriteriaParser,
        classifier: RuleBasedCriteriaClassifier,
        cypher_builder: CypherQueryBuilder,
        graph_adapter: GraphAdapter,
        rag_verifier: UnstructuredRAGVerifier,
        settings: Optional[Settings] = None,
    ) -> None:
        self.parser = parser
        self.classifier = classifier
        self.cypher_builder = cypher_builder
        self.graph = graph_adapter
        self.rag = rag_verifier
        self.settings = settings or get_settings()

    def run(
        self,
        trial: TrialMetadata,
        force_fallback: bool = False,
    ) -> PipelineResult:
        # Stage 2: Parse raw text into strict intermediate JSON
        parsed = self.parser.parse(trial.nct_id, trial.raw_eligibility_criteria)

        # Stage 3: Deterministic rule-based classification
        classified = self.classifier.classify_all(parsed.criteria)

        # Pre-populate serialized NLP statements for unstructured (and preview for all)
        for cc in classified:
            cc.serialized_nlp = serialize_criterion_to_nlp(cc.criterion)

        trace = PipelineTrace(
            execution_path=ExecutionPath.COMBINED_QUERY,
            deployment_mode=self.settings.mode_label,
            llm_provider=self.settings.llm_provider,
            embedding_provider=self.settings.embedding_provider,
            data_backend=self.settings.data_backend,
            base_prescreen_count=sum(1 for c in classified if c.routing_tag == RoutingTag.BASE_PRESCREEN),
            structured_count=sum(1 for c in classified if c.routing_tag == RoutingTag.STRUCTURED),
            unstructured_count=sum(1 for c in classified if c.routing_tag == RoutingTag.UNSTRUCTURED),
        )

        # Stage 4 Step 1: Primary Path — Combined Structured Cypher Query
        combined = self.cypher_builder.build_combined_query(classified)
        trace.combined_cypher_query = combined.query
        trace.combined_cypher_params = combined.params

        shortlisted_ids: List[str] = []
        fallback_triggered = force_fallback

        if not force_fallback:
            try:
                shortlisted_ids = self.graph.execute_cypher(combined.query, combined.params)
                if len(shortlisted_ids) == 0:
                    fallback_triggered = True
                    trace.notes.append(
                        "Combined Cypher query returned 0 patients; triggering Option-B pre-screening fallback."
                    )
            except Exception as exc:
                fallback_triggered = True
                trace.combined_query_error = str(exc)
                trace.notes.append(
                    f"Combined Cypher query failed ({exc}); triggering Option-B pre-screening fallback."
                )
        else:
            trace.notes.append("Option-B fallback explicitly requested for inspection.")

        escalated_ids: List[str] = []
        atomic_queries: Dict[str, Tuple[str, Dict]] = {}

        # Stage 4 Step 2: Fallback Path — Pre-Screening + Individual Query Decomposition
        if fallback_triggered:
            trace.execution_path = ExecutionPath.FALLBACK_PRESCREEN
            prescreen = self.cypher_builder.build_prescreen_query(classified)
            trace.prescreen_cypher_query = prescreen.query
            trace.prescreen_cypher_params = prescreen.params
            shortlisted_ids = self.graph.execute_cypher(prescreen.query, prescreen.params)

            remaining_structured = [c for c in classified if c.routing_tag == RoutingTag.STRUCTURED]
            for cc in remaining_structured:
                if not shortlisted_ids:
                    break
                atomic = self.cypher_builder.build_atomic_query(cc, shortlisted_ids)
                cc.generated_cypher = atomic.query
                cc.cypher_params = atomic.params
                atomic_queries[cc.criterion.criterion_id] = (atomic.query, atomic.params)
                try:
                    hits = self.graph.execute_cypher(atomic.query, atomic.params)
                    if len(hits) == 0:
                        cc.escalated = True
                        cc.escalation_reason = (
                            "Atomic structured Cypher query returned 0 patients across pre-screened cohort."
                        )
                        escalated_ids.append(cc.criterion.criterion_id)
                except Exception as exc:
                    cc.escalated = True
                    cc.escalation_reason = f"Atomic structured Cypher query failed: {exc}"
                    escalated_ids.append(cc.criterion.criterion_id)
        else:
            # Attach combined query preview to structured/base criteria for UI transparency
            for cc in classified:
                if cc.routing_tag in {RoutingTag.BASE_PRESCREEN, RoutingTag.STRUCTURED}:
                    cc.generated_cypher = combined.query
                    cc.cypher_params = combined.params

        trace.escalated_criteria_ids = escalated_ids
        trace.escalated_count = len(escalated_ids)
        trace.shortlisted_patient_ids = shortlisted_ids

        profiles = self.graph.get_patient_profiles(shortlisted_ids)
        patient_results: List[PatientMatchResult] = []

        # Stage 4 Step 3 & Stage 5: Evaluate & Reconcile per patient (TM-03, TM-04, TM-05)
        patient_escalations: List[Dict[str, str]] = []
        for pid in shortlisted_ids:
            prof = profiles.get(pid, {"patient_id": pid, "name": pid, "age": 0, "gender": "Unknown"})
            reconciled_list: List[ReconciledCriterion] = []

            for cc in classified:
                c = cc.criterion
                structured_ev: Optional[StructuredEvidence] = None
                unstructured_ev: Optional[UnstructuredEvidence] = None
                pair_escalated = cc.escalated
                pair_esc_reason = cc.escalation_reason

                # Structured Neo4j evidence for BASE_PRESCREEN / STRUCTURED
                if cc.routing_tag in {RoutingTag.BASE_PRESCREEN, RoutingTag.STRUCTURED}:
                    sev = self.graph.evaluate_structured_criterion_detailed(pid, c)
                    q_used, q_params = atomic_queries.get(
                        c.criterion_id, (cc.generated_cypher, cc.cypher_params)
                    )
                    structured_ev = StructuredEvidence(
                        status=sev.status,
                        evidence_state=sev.evidence_state,
                        cypher_query=q_used,
                        cypher_params=q_params or {},
                        observed_values=sev.observed_values,
                        provenance=sev.provenance,
                        explanation=sev.explanation,
                    )

                # TM-04: Patient- and criterion-aware RAG escalation
                is_missing_for_patient = structured_ev is not None and structured_ev.status == CriterionStatus.INSUFFICIENT_DATA
                is_cross_check = c.entity.strip().lower() in CROSS_CHECK_ENTITIES

                if is_missing_for_patient and not pair_escalated:
                    pair_escalated = True
                    pair_esc_reason = "PATIENT_RECORD_MISSING"
                    patient_escalations.append(
                        {"patient_id": pid, "criterion_id": c.criterion_id, "reason": pair_esc_reason}
                    )
                elif cc.escalated:
                    patient_escalations.append(
                        {"patient_id": pid, "criterion_id": c.criterion_id, "reason": "COHORT_ESCALATED"}
                    )

                needs_rag = (
                    cc.routing_tag == RoutingTag.UNSTRUCTURED
                    or pair_escalated
                    or is_missing_for_patient
                    or is_cross_check
                )

                if needs_rag:
                    nlp_stmt = cc.serialized_nlp or serialize_criterion_to_nlp(c)
                    unstructured_ev = self.rag.verify(patient_id=pid, serialized_nlp=nlp_stmt)

                final_status, ev_state, conflict_expl = self._reconcile(
                    c.entity, structured_ev, unstructured_ev
                )
                impact = _compute_impact(c.type, final_status)

                # TM-11: End-to-end per-(patient_id, criterion_id) decision trace
                d_trace: List[DecisionTraceStep] = [
                    DecisionTraceStep(
                        stage="classifier",
                        decision=cc.routing_tag.value,
                        detail=cc.routing_reason,
                    )
                ]
                if structured_ev is not None:
                    d_trace.append(
                        DecisionTraceStep(
                            stage="structured_graph",
                            decision=structured_ev.status.value,
                            detail=f"{structured_ev.evidence_state.value}: {structured_ev.explanation}",
                        )
                    )
                if pair_escalated:
                    d_trace.append(
                        DecisionTraceStep(
                            stage="escalation",
                            decision="ESCALATED_TO_RAG",
                            detail=pair_esc_reason or "Unspecified",
                        )
                    )
                if unstructured_ev is not None:
                    d_trace.append(
                        DecisionTraceStep(
                            stage="milvus_rag",
                            decision=f"{unstructured_ev.status.value} ({unstructured_ev.verification_status.value})",
                            detail=f"{len(unstructured_ev.retrieved_chunks)} chunk(s) retrieved; {unstructured_ev.reasoning}",
                        )
                    )
                d_trace.append(
                    DecisionTraceStep(
                        stage="reconciliation",
                        decision=final_status.value,
                        detail=conflict_expl or f"impact={impact.value}",
                    )
                )

                reconciled_list.append(
                    ReconciledCriterion(
                        criterion_id=c.criterion_id,
                        type=c.type,
                        category=c.category,
                        entity=c.entity,
                        raw_text=c.raw_text,
                        routing_tag=cc.routing_tag,
                        escalated=pair_escalated,
                        escalation_reason=pair_esc_reason,
                        evidence_state=ev_state,
                        status=final_status,
                        eligibility_impact=impact,
                        structured_evidence=structured_ev,
                        unstructured_evidence=unstructured_ev,
                        conflict_explanation=conflict_expl,
                        decision_trace=d_trace,
                    )
                )

            (
                overall,
                inc_m,
                inc_t,
                exc_trig,
                exc_t,
                conflicts,
                insuff,
            ) = _compute_overall(reconciled_list)

            patient_results.append(
                PatientMatchResult(
                    patient_id=pid,
                    patient_name=prof.get("name", pid),
                    age=int(prof.get("age", 0)),
                    gender=str(prof.get("gender", "Unknown")),
                    overall_eligibility=overall,
                    inclusion_matched=inc_m,
                    inclusion_total=inc_t,
                    exclusions_triggered=exc_trig,
                    exclusions_total=exc_t,
                    conflict_count=conflicts,
                    insufficient_data_count=insuff,
                    criteria_results=reconciled_list,
                )
            )

        trace.patient_escalations = patient_escalations
        # Prioritize patients with conflicts first for physician review, then eligible
        priority = {
            OverallEligibility.NEEDS_REVIEW: 0,
            OverallEligibility.ELIGIBLE: 1,
            OverallEligibility.INSUFFICIENT_DATA: 2,
            OverallEligibility.INELIGIBLE: 3,
            OverallEligibility.EXCLUDED: 4,
        }
        patient_results.sort(key=lambda r: (priority.get(r.overall_eligibility, 9), -r.conflict_count, r.patient_id))

        return PipelineResult(
            trial=trial,
            trace=trace,
            classified_criteria=classified,
            patients=patient_results,
        )

    def _reconcile(
        self,
        entity: str,
        structured: Optional[StructuredEvidence],
        unstructured: Optional[UnstructuredEvidence],
    ) -> Tuple[CriterionStatus, EvidenceState, Optional[str]]:
        """Stage 5 reconciliation resolving Neo4j vs. Milvus RAG evidence (TM-03)."""
        if structured is None and unstructured is None:
            return CriterionStatus.INSUFFICIENT_DATA, EvidenceState.INSUFFICIENT, None
        if structured is None:
            return unstructured.status, unstructured.evidence_state, None  # type: ignore[union-attr]
        if unstructured is None:
            return structured.status, structured.evidence_state, None

        s_st = structured.status
        u_st = unstructured.status

        # TM-03: Absent/undocumented structured edge + concrete unstructured evidence = RECOVERED (not a contradiction!)
        if s_st == CriterionStatus.INSUFFICIENT_DATA or structured.evidence_state == EvidenceState.ABSENT_UNDOCUMENTED:
            return u_st, unstructured.evidence_state, None

        # Unstructured missing -> retain structured verdict
        if u_st == CriterionStatus.INSUFFICIENT_DATA:
            return s_st, structured.evidence_state, None

        # Direct contradiction between explicit structured evidence and unstructured clinical note/report -> CONFLICT
        if (s_st == CriterionStatus.MATCH and u_st == CriterionStatus.NO_MATCH) or (
            s_st == CriterionStatus.NO_MATCH and u_st == CriterionStatus.MATCH
        ):
            s_vals = ", ".join(str(v) for v in structured.observed_values) or structured.explanation
            doc_hint = ""
            if unstructured.quoted_snippets:
                sn = unstructured.quoted_snippets[0]
                doc_hint = f" [{sn.get('doc_type', 'note')} {sn.get('doc_date', '')}]"
            explanation = (
                f"Discrepancy for '{entity}': Structured Neo4j reports {s_st.value} ({s_vals}), "
                f"whereas unstructured clinical documentation{doc_hint} reports {u_st.value} "
                f"({unstructured.reasoning})"
            )
            return CriterionStatus.CONFLICT, EvidenceState.CONTRADICTORY, explanation

        return s_st, structured.evidence_state, None
