"""Strict Pydantic intermediate schemas and audit data models."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, model_validator

from core.operators import validate_operator_value


class CriterionType(str, Enum):
    INCLUSION = "INCLUSION"
    EXCLUSION = "EXCLUSION"


class CriterionCategory(str, Enum):
    DEMOGRAPHICS = "DEMOGRAPHICS"
    CONDITION = "CONDITION"
    MEDICATION = "MEDICATION"
    LAB = "LAB"
    PROCEDURE = "PROCEDURE"
    CLINICAL_ASSESSMENT = "CLINICAL_ASSESSMENT"
    IMAGING = "IMAGING"
    OTHER = "OTHER"


class CriterionOperator(str, Enum):
    EQ = "EQ"
    NEQ = "NEQ"
    GT = "GT"
    GTE = "GTE"
    LT = "LT"
    LTE = "LTE"
    BETWEEN = "BETWEEN"
    EXISTS = "EXISTS"
    NOT_EXISTS = "NOT_EXISTS"
    IN = "IN"
    WITHIN_TIMEFRAME = "WITHIN_TIMEFRAME"


class RoutingTag(str, Enum):
    BASE_PRESCREEN = "BASE_PRESCREEN"
    STRUCTURED = "STRUCTURED"
    UNSTRUCTURED = "UNSTRUCTURED"


class CriterionStatus(str, Enum):
    MATCH = "MATCH"
    NO_MATCH = "NO_MATCH"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    CONFLICT = "CONFLICT"


class EvidenceState(str, Enum):
    """Explicit epistemic distinction between absent, negative, positive, and contradictory evidence (TM-03)."""

    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    ABSENT_UNDOCUMENTED = "ABSENT_UNDOCUMENTED"
    INSUFFICIENT = "INSUFFICIENT"
    CONTRADICTORY = "CONTRADICTORY"


class EvidenceProvenance(BaseModel):
    """Traceable origin metadata attached to every evidence-backed decision (TM-05)."""

    source_system: str  # "neo4j" | "milvus_rag" | "in_memory_graph"
    source_id: str      # e.g., "Condition:E11", "LabResult:4548-4", "DOC-1005-A"
    record_date: Optional[str] = None
    unit: Optional[str] = None
    value_raw: Optional[Any] = None
    excerpt: Optional[str] = None
    retrieval_score: Optional[float] = None


class ExecutionPath(str, Enum):
    COMBINED_QUERY = "COMBINED_QUERY"
    FALLBACK_PRESCREEN = "FALLBACK_PRESCREEN"


class EligibilityImpact(str, Enum):
    SATISFIED = "SATISFIED"          # Inclusion matched
    NOT_MET = "NOT_MET"              # Inclusion failed
    EXCLUDED = "EXCLUDED"            # Exclusion matched (disqualified)
    CLEARED = "CLEARED"              # Exclusion not matched (safe)
    NEEDS_REVIEW = "NEEDS_REVIEW"    # Conflict detected
    UNKNOWN = "UNKNOWN"              # Insufficient data


class OverallEligibility(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    EXCLUDED = "EXCLUDED"
    INELIGIBLE = "INELIGIBLE"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


ScalarValue = Union[str, int, float, bool, None]
CriterionValue = Union[ScalarValue, List[Union[str, int, float, bool]]]


class Criterion(BaseModel):
    """Fixed intermediate JSON schema emitted by Stage 2 LLM criteria parsing."""

    criterion_id: str = Field(..., min_length=1, description="Stable unique criterion ID.")
    type: CriterionType
    category: CriterionCategory
    entity: str = Field(..., min_length=1, description="Normalized medical concept.")
    operator: CriterionOperator
    value: CriterionValue = None
    unit: Optional[str] = None
    timeframe: Optional[str] = None
    raw_text: str = Field(..., min_length=1, description="Original excerpt from trial protocol.")

    @model_validator(mode="after")
    def validate_operator_and_value(self) -> "Criterion":
        validate_operator_value(self.operator, self.value, timeframe=self.timeframe)
        return self


class ParsedCriteriaPayload(BaseModel):
    """Container validated after LLM parsing."""

    nct_id: str
    criteria: List[Criterion] = Field(default_factory=list)


class ClassifiedCriterion(BaseModel):
    """Criterion enriched with deterministic Stage 3 routing metadata."""

    criterion: Criterion
    routing_tag: RoutingTag
    schema_target: Optional[str] = None
    routing_reason: str
    generated_cypher: Optional[str] = None
    cypher_params: Dict[str, Any] = Field(default_factory=dict)
    serialized_nlp: Optional[str] = None
    escalated: bool = False
    escalation_reason: Optional[str] = None


class TrialMetadata(BaseModel):
    nct_id: str
    title: str
    status: str = "UNKNOWN"
    phase: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    sponsor: str = "Unknown Sponsor"
    brief_summary: str = ""
    raw_eligibility_criteria: str
    source: str = "clinicaltrials.gov"


class DocumentChunk(BaseModel):
    chunk_id: str
    patient_id: str
    doc_id: str
    doc_type: str  # clinical_note | radiology_report | lab_report | discharge_summary
    doc_date: str
    chunk_text: str
    score: Optional[float] = None


class StructuredEvidence(BaseModel):
    source: str = "neo4j"
    status: CriterionStatus
    evidence_state: EvidenceState = EvidenceState.INSUFFICIENT
    cypher_query: Optional[str] = None
    cypher_params: Dict[str, Any] = Field(default_factory=dict)
    observed_values: List[Any] = Field(default_factory=list)
    provenance: List[EvidenceProvenance] = Field(default_factory=list)
    explanation: str = ""


class UnstructuredVerification(BaseModel):
    """LLM verification result over patient-scoped Milvus RAG chunks."""

    status: CriterionStatus
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        default=0.0,
        description="Uncalibrated heuristic evidence-strength score, NOT a statistical probability (TM-10).",
    )
    reasoning: str
    quoted_snippets: List[Dict[str, str]] = Field(default_factory=list)


class ExplanationVerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PARTIAL = "PARTIAL"
    UNVERIFIED = "UNVERIFIED"


class DecisionTraceStep(BaseModel):
    """Single stage entry in per-(patient_id, criterion_id) end-to-end decision trace (TM-11)."""

    stage: str
    decision: str
    detail: str = ""


class UnstructuredEvidence(BaseModel):
    source: str = "milvus_rag"
    serialized_nlp: str
    status: CriterionStatus
    evidence_state: EvidenceState = EvidenceState.INSUFFICIENT
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        default=0.0,
        description="Uncalibrated heuristic evidence-strength score, NOT a statistical probability (TM-10).",
    )
    reasoning: str = ""
    verification_status: ExplanationVerificationStatus = ExplanationVerificationStatus.UNVERIFIED
    unverified_quotes: List[str] = Field(default_factory=list)
    retrieved_chunks: List[DocumentChunk] = Field(default_factory=list)
    quoted_snippets: List[Dict[str, str]] = Field(default_factory=list)
    provenance: List[EvidenceProvenance] = Field(default_factory=list)


class ReconciledCriterion(BaseModel):
    criterion_id: str
    type: CriterionType
    category: CriterionCategory
    entity: str
    raw_text: str
    routing_tag: RoutingTag
    escalated: bool = False
    escalation_reason: Optional[str] = None
    evidence_state: EvidenceState = EvidenceState.INSUFFICIENT
    status: CriterionStatus
    eligibility_impact: EligibilityImpact
    structured_evidence: Optional[StructuredEvidence] = None
    unstructured_evidence: Optional[UnstructuredEvidence] = None
    conflict_explanation: Optional[str] = None
    decision_trace: List[DecisionTraceStep] = Field(default_factory=list)


class PatientMatchResult(BaseModel):
    patient_id: str
    patient_name: str
    age: int
    gender: str
    overall_eligibility: OverallEligibility
    inclusion_matched: int = 0
    inclusion_total: int = 0
    exclusions_triggered: int = 0
    exclusions_total: int = 0
    conflict_count: int = 0
    insufficient_data_count: int = 0
    criteria_results: List[ReconciledCriterion] = Field(default_factory=list)


class PipelineTrace(BaseModel):
    execution_path: ExecutionPath
    deployment_mode: str
    llm_provider: str
    embedding_provider: str
    data_backend: str
    base_prescreen_count: int = 0
    structured_count: int = 0
    unstructured_count: int = 0
    escalated_count: int = 0
    combined_query_error: Optional[str] = None
    combined_cypher_query: Optional[str] = None
    combined_cypher_params: Dict[str, Any] = Field(default_factory=dict)
    prescreen_cypher_query: Optional[str] = None
    prescreen_cypher_params: Dict[str, Any] = Field(default_factory=dict)
    escalated_criteria_ids: List[str] = Field(default_factory=list)
    patient_escalations: List[Dict[str, str]] = Field(default_factory=list)
    shortlisted_patient_ids: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)


class PipelineResult(BaseModel):
    trial: TrialMetadata
    trace: PipelineTrace
    classified_criteria: List[ClassifiedCriterion]
    patients: List[PatientMatchResult]
