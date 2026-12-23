export type CriterionType = "INCLUSION" | "EXCLUSION";
export type RoutingTag = "BASE_PRESCREEN" | "STRUCTURED" | "UNSTRUCTURED";
export type CriterionStatus = "MATCH" | "NO_MATCH" | "INSUFFICIENT_DATA" | "CONFLICT";
export type ExecutionPath = "COMBINED_QUERY" | "FALLBACK_PRESCREEN";
export type OverallEligibility =
  | "ELIGIBLE"
  | "EXCLUDED"
  | "INELIGIBLE"
  | "NEEDS_REVIEW"
  | "INSUFFICIENT_DATA";

export type UserRole = "doctor" | "admin";
export type DoctorTab = "trials" | "interpretation" | "cohort" | "review";
export type AdminTab = "trials" | "criteria" | "overview" | "reconciliation" | "deployment" | "evals";

export interface CriterionOverride {
  category?: string;
  entity?: string;
  operator?: string;
  value?: string | number | boolean | (string | number | boolean)[] | null;
  unit?: string | null;
  timeframe?: string | null;
  routing_tag?: RoutingTag;
}
export type PhysicianDecision = "CONFIRMED_ELIGIBLE" | "EXCLUDED" | "LAB_REQUESTED";

export interface HealthInfo {
  status: string;
  deployment_mode: string;
  mode_label: string;
  llm_provider: string;
  embedding_provider: string;
  data_backend: string;
  prompt_adapter: string;
}

export interface Criterion {
  criterion_id: string;
  type: CriterionType;
  category: string;
  entity: string;
  operator: string;
  value: string | number | boolean | (string | number | boolean)[] | null;
  unit?: string | null;
  timeframe?: string | null;
  raw_text: string;
}

export interface ClassifiedCriterion {
  criterion: Criterion;
  routing_tag: RoutingTag;
  schema_target?: string | null;
  routing_reason: string;
  generated_cypher?: string | null;
  cypher_params: Record<string, unknown>;
  serialized_nlp?: string | null;
  escalated: boolean;
  escalation_reason?: string | null;
}

export interface TrialMetadata {
  nct_id: string;
  title: string;
  status: string;
  phase: string[];
  conditions: string[];
  sponsor: string;
  brief_summary: string;
  raw_eligibility_criteria: string;
  source: string;
}

export interface DocumentChunk {
  chunk_id: string;
  patient_id: string;
  doc_id: string;
  doc_type: string;
  doc_date: string;
  chunk_text: string;
  score?: number | null;
}

export interface StructuredEvidence {
  source: string;
  status: CriterionStatus;
  cypher_query?: string | null;
  cypher_params: Record<string, unknown>;
  observed_values: unknown[];
  explanation: string;
}

export interface UnstructuredEvidence {
  source: string;
  serialized_nlp: string;
  status: CriterionStatus;
  confidence: number;
  reasoning: string;
  retrieved_chunks: DocumentChunk[];
  quoted_snippets: Record<string, string>[];
}

export interface ReconciledCriterion {
  criterion_id: string;
  type: CriterionType;
  category: string;
  entity: string;
  raw_text: string;
  routing_tag: RoutingTag;
  escalated: boolean;
  status: CriterionStatus;
  eligibility_impact: string;
  structured_evidence?: StructuredEvidence | null;
  unstructured_evidence?: UnstructuredEvidence | null;
  conflict_explanation?: string | null;
}

export interface PatientMatchResult {
  patient_id: string;
  patient_name: string;
  age: number;
  gender: string;
  overall_eligibility: OverallEligibility;
  inclusion_matched: number;
  inclusion_total: number;
  exclusions_triggered: number;
  exclusions_total: number;
  conflict_count: number;
  insufficient_data_count: number;
  criteria_results: ReconciledCriterion[];
}

export interface PipelineTrace {
  execution_path: ExecutionPath;
  deployment_mode: string;
  llm_provider: string;
  embedding_provider: string;
  data_backend: string;
  base_prescreen_count: number;
  structured_count: number;
  unstructured_count: number;
  escalated_count: number;
  combined_query_error?: string | null;
  combined_cypher_query?: string | null;
  prescreen_cypher_query?: string | null;
  escalated_criteria_ids: string[];
  shortlisted_patient_ids: string[];
  notes: string[];
}

export interface PipelineResult {
  trial: TrialMetadata;
  trace: PipelineTrace;
  classified_criteria: ClassifiedCriterion[];
  patients: PatientMatchResult[];
}

export type LogLevel = "INFO" | "ROUTE" | "QUERY" | "WARN" | "DONE";

export interface PipelineLogEntry {
  id: string;
  timestamp: string;
  level: LogLevel;
  stage: string;
  message: string;
  detail?: string;
}

export interface PatientCondition {
  code?: string;
  name: string;
  diagnosed_date?: string;
  status?: string;
}

export interface PatientMedication {
  code?: string;
  name: string;
  dosage?: string;
  frequency?: string;
  route?: string;
  refills?: number;
  start_date?: string;
  end_date?: string | null;
  status?: string;
}

export interface PatientAllergy {
  code?: string;
  substance: string;
  category?: string;
  reaction?: string;
  severity?: string;
  status?: string;
}

export interface PatientVitals {
  date?: string;
  bp_systolic?: number;
  bp_diastolic?: number;
  bp_unit?: string;
  heart_rate?: number;
  temperature_c?: number;
  spo2_pct?: number;
  height_cm?: number;
  weight_kg?: number;
  bmi?: number;
  ecg_summary?: string;
}

export interface PatientLab {
  code?: string;
  name: string;
  value: number | string;
  unit?: string;
  reference_range?: string;
  abnormal_flag?: "NORMAL" | "HIGH" | "LOW" | string;
  date?: string;
}

export interface PatientProcedure {
  code?: string;
  name: string;
  date?: string;
}

export interface PatientSocialHistory {
  smoking_status?: string;
  pack_years?: number;
  alcohol_use?: string;
}

export interface PatientFamilyHistoryItem {
  relation: string;
  condition: string;
  age_of_onset?: number;
}

export interface PatientImmunization {
  cvx_code?: string;
  vaccine: string;
  date?: string;
  status?: string;
}

export interface PatientProfile {
  patient_id: string;
  name?: string;
  age?: number;
  gender?: string;
  mrn?: string;
  birth_date?: string;
  biological_sex?: string;
  gender_identity?: string;
  race_ethnicity?: string;
  insurance_type?: string;
  city_state?: string;
  phone_synthetic?: string;
  persona?: string;
  conditions?: PatientCondition[];
  medications?: PatientMedication[];
  allergies?: PatientAllergy[];
  vitals?: PatientVitals;
  labs?: PatientLab[];
  procedures?: PatientProcedure[];
  social_history?: PatientSocialHistory;
  family_history?: PatientFamilyHistoryItem[];
  immunizations?: PatientImmunization[];
}
