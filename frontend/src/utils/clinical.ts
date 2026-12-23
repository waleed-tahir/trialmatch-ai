import type {
  Criterion,
  PatientMatchResult,
  PhysicianDecision,
  PipelineLogEntry,
  PipelineResult,
  RoutingTag,
} from "../types";

export const DOCTOR_MAPPING_OPTIONS: {
  tag: RoutingTag;
  label: string;
  short: string;
  description: string;
}[] = [
  {
    tag: "BASE_PRESCREEN",
    label: "Core Demographics",
    short: "Core Info",
    description: "Basic patient age, sex, and primary diagnosis",
  },
  {
    tag: "STRUCTURED",
    label: "Medical Chart & Labs",
    short: "Chart & Labs",
    description: "Recorded diagnoses, medications, and lab values",
  },
  {
    tag: "UNSTRUCTURED",
    label: "Clinical Notes & Imaging",
    short: "Notes & Imaging",
    description: "Physician narrative notes and radiology reports",
  },
];

export function getDoctorMappingLabel(tag: RoutingTag): string {
  return (
    DOCTOR_MAPPING_OPTIONS.find((opt) => opt.tag === tag)?.label ??
    "Clinical Notes & Imaging"
  );
}

export function formatCriterionValue(criterion: Criterion): string {
  const { operator, value, unit } = criterion;
  const u = unit ? ` ${unit}` : "";
  if (operator === "EXISTS") return "Must be documented";
  if (operator === "NOT_EXISTS") return "Must not be present";
  if (Array.isArray(value)) {
    if (operator === "BETWEEN" && value.length === 2) {
      return `${value[0]} to ${value[1]}${u}`;
    }
    return value.join(", ") + u;
  }
  if (value === null || value === undefined || value === "") {
    return "See protocol text";
  }
  const opMap: Record<string, string> = {
    EQ: "Equal to",
    NEQ: "Not equal to",
    GT: ">",
    GTE: "≥",
    LT: "<",
    LTE: "≤",
    IN: "One of:",
    WITHIN_TIMEFRAME: "Within",
  };
  return `${opMap[operator] || operator} ${value}${u}`.trim();
}

export function computeOverallCriteriaMetPct(patient: PatientMatchResult): {
  met: number;
  total: number;
  pct: number;
  inclusionPct: number;
  exclusionsClear: number;
} {
  const inclusionPct =
    patient.inclusion_total > 0
      ? Math.round((patient.inclusion_matched / patient.inclusion_total) * 100)
      : 100;
  const exclusionsClear = Math.max(0, patient.exclusions_total - patient.exclusions_triggered);
  const total = patient.inclusion_total + patient.exclusions_total;
  const met = patient.inclusion_matched + exclusionsClear;
  const pct = total > 0 ? Math.round((met / total) * 100) : 100;
  return { met, total, pct, inclusionPct, exclusionsClear };
}

export function computeMatchConfidence(patient: PatientMatchResult): number {
  const incRatio =
    patient.inclusion_total > 0 ? patient.inclusion_matched / patient.inclusion_total : 1;

  let score = incRatio * 100;

  if (patient.exclusions_triggered > 0) {
    score = Math.min(score, 35) - (patient.exclusions_triggered - 1) * 10;
  }

  score -= patient.conflict_count * 7;
  score -= patient.insufficient_data_count * 4;

  const ragConfs = patient.criteria_results
    .map((cr) => cr.unstructured_evidence?.confidence)
    .filter((v): v is number => typeof v === "number" && v > 0);

  if (ragConfs.length > 0) {
    const avgRag = (ragConfs.reduce((a, b) => a + b, 0) / ragConfs.length) * 100;
    score = score * 0.78 + avgRag * 0.22;
  }

  return Math.max(8, Math.min(99, Math.round(score)));
}

export function derivePrimaryConditions(patient: PatientMatchResult): string {
  const conditions: string[] = [];
  for (const cr of patient.criteria_results) {
    if (
      cr.category === "CONDITION" &&
      cr.type === "INCLUSION" &&
      (cr.status === "MATCH" || cr.status === "CONFLICT")
    ) {
      const entity = cr.entity.trim();
      if (entity && !conditions.includes(entity)) {
        conditions.push(entity);
      }
    }
  }
  if (conditions.length > 0) {
    return conditions.slice(0, 2).join(", ");
  }
  const fallback = patient.criteria_results.find((c) => c.category === "CONDITION");
  return fallback ? fallback.entity : "Evaluated Candidate";
}

export function formatCategoryLabel(category: string): string {
  const map: Record<string, string> = {
    DEMOGRAPHICS: "Demographics",
    CONDITION: "Condition",
    MEDICATION: "Medication",
    LAB: "Lab Result",
    PROCEDURE: "Procedure",
    CLINICAL_ASSESSMENT: "Clinical Assessment",
    IMAGING: "Imaging",
    OTHER: "Clinical Note",
  };
  return map[category] || category.replace(/_/g, " ");
}

export function sanitizeClinicalText(text: string): string {
  return text
    .replace(/\bNeo4j\b/gi, "medical chart")
    .replace(/\bMilvus\b/gi, "clinical notes")
    .replace(/\bCypher\b/gi, "chart record")
    .replace(/\bRAG\b/gi, "note review")
    .replace(/\bLLM\b/gi, "automated review")
    .replace(/\bvector DB\b/gi, "note archive")
    .replace(/\bgraph records?\b/gi, "chart records")
    .replace(/\bgraph DB\b/gi, "medical chart")
    .replace(/\bembeddings?\b/gi, "note index")
    .replace(/\bschema\b/gi, "record structure");
}

export function getHighlightTerms(entity: string, rawText: string): string[] {
  const stop = new Set([
    "patient",
    "with",
    "from",
    "that",
    "have",
    "within",
    "months",
    "years",
    "history",
    "documented",
    "evidence",
    "confirmed",
    "class",
    "level",
    "score",
    "none",
    "active",
  ]);
  const tokens = `${entity} ${rawText}`
    .toLowerCase()
    .split(/[^a-z0-9.+/-]+/)
    .filter((t) => t.length >= 4 && !stop.has(t));
  return Array.from(new Set(tokens)).slice(0, 8);
}

export function exportCohortCsv(
  patients: PatientMatchResult[],
  nctId: string,
  isAdmin: boolean,
  decisions: Record<string, PhysicianDecision>
) {
  const headers = isAdmin
    ? [
        "Patient ID",
        "Patient Name",
        "Age",
        "Gender",
        "Primary Condition",
        "Overall Eligibility",
        "Physician Decision",
        "Inclusion Matched",
        "Inclusion Total",
        "Exclusions Triggered",
        "Conflicts",
        "Insufficient Data",
        "Match Confidence (%)",
      ]
    : [
        "Patient ID",
        "Patient Name",
        "Age",
        "Gender",
        "Primary Condition",
        "Eligibility Status",
        "Physician Review",
        "Inclusion Score",
        "Conflicts",
        "Match Confidence (%)",
      ];

  const rows = patients.map((p) => {
    const conf = computeMatchConfidence(p);
    const cond = derivePrimaryConditions(p);
    const dec = decisions[p.patient_id] ?? "Pending";
    if (isAdmin) {
      return [
        p.patient_id,
        p.patient_name,
        String(p.age),
        p.gender,
        cond,
        p.overall_eligibility,
        dec,
        String(p.inclusion_matched),
        String(p.inclusion_total),
        String(p.exclusions_triggered),
        String(p.conflict_count),
        String(p.insufficient_data_count),
        String(conf),
      ];
    }
    return [
      p.patient_id,
      p.patient_name,
      String(p.age),
      p.gender,
      cond,
      p.overall_eligibility.replace(/_/g, " "),
      dec.replace(/_/g, " "),
      `${p.inclusion_matched}/${p.inclusion_total}`,
      String(p.conflict_count),
      String(conf),
    ];
  });

  const escape = (v: string) => `"${v.replace(/"/g, '""')}"`;
  const csv = [headers.map(escape).join(","), ...rows.map((r) => r.map(escape).join(","))].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${nctId}_${isAdmin ? "admin_cohort" : "patient_cohort"}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

export function buildExecutionLogs(
  result: PipelineResult,
  elapsedMs: number
): PipelineLogEntry[] {
  const baseTime = new Date(Date.now() - elapsedMs);
  const ts = (offsetMs: number) => {
    const d = new Date(baseTime.getTime() + Math.min(offsetMs, elapsedMs));
    return d.toISOString().split("T")[1].slice(0, 12);
  };

  const logs: PipelineLogEntry[] = [
    {
      id: "log-ingest",
      timestamp: ts(0),
      level: "INFO",
      stage: "INGESTION",
      message: `Loaded protocol ${result.trial.nct_id} (${result.trial.phase.join(", ") || "Trial"}) from ${result.trial.source}.`,
      detail: result.trial.title,
    },
    {
      id: "log-parse",
      timestamp: ts(Math.round(elapsedMs * 0.14)),
      level: "INFO",
      stage: "CRITERIA_PARSER",
      message: `Parsed ${result.classified_criteria.length} eligibility criteria into strict intermediate JSON using provider "${result.trace.llm_provider}".`,
    },
    {
      id: "log-route",
      timestamp: ts(Math.round(elapsedMs * 0.28)),
      level: "ROUTE",
      stage: "RULE_CLASSIFIER",
      message: `Classified criteria → BASE_PRESCREEN: ${result.trace.base_prescreen_count}, STRUCTURED: ${result.trace.structured_count}, UNSTRUCTURED: ${result.trace.unstructured_count}, ESCALATED: ${result.trace.escalated_count}.`,
      detail:
        result.trace.escalated_criteria_ids.length > 0
          ? `Escalated IDs: ${result.trace.escalated_criteria_ids.join(", ")}`
          : "No zero-patient escalations triggered.",
    },
  ];

  if (result.trace.combined_cypher_query) {
    logs.push({
      id: "log-combined",
      timestamp: ts(Math.round(elapsedMs * 0.42)),
      level: result.trace.execution_path === "COMBINED_QUERY" ? "QUERY" : "WARN",
      stage: "NEO4J_COMBINED",
      message:
        result.trace.execution_path === "COMBINED_QUERY"
          ? `Combined Cypher query succeeded — ${result.patients.length} shortlisted candidates.`
          : `Combined Cypher returned 0 candidates or failed; switching to FALLBACK_PRESCREEN.`,
      detail: [result.trace.combined_cypher_query, result.trace.combined_query_error]
        .filter(Boolean)
        .join("\n\nError: "),
    });
  }

  if (result.trace.prescreen_cypher_query) {
    logs.push({
      id: "log-prescreen",
      timestamp: ts(Math.round(elapsedMs * 0.52)),
      level: "QUERY",
      stage: "NEO4J_PRESCREEN",
      message: `Executed base pre-screen Cypher query across ${result.trace.data_backend} backend.`,
      detail: result.trace.prescreen_cypher_query,
    });
  }

  result.classified_criteria.forEach((cc, i) => {
    if (cc.escalated) {
      logs.push({
        id: `log-esc-${cc.criterion.criterion_id}`,
        timestamp: ts(Math.round(elapsedMs * (0.58 + i * 0.02))),
        level: "WARN",
        stage: "ESCALATION",
        message: `Criterion ${cc.criterion.criterion_id} (${cc.criterion.entity}) escalated from structured query to Milvus RAG + LLM.`,
        detail: cc.escalation_reason || cc.routing_reason,
      });
    } else if (cc.routing_tag === "UNSTRUCTURED") {
      logs.push({
        id: `log-rag-${cc.criterion.criterion_id}`,
        timestamp: ts(Math.round(elapsedMs * (0.6 + i * 0.02))),
        level: "QUERY",
        stage: "MILVUS_RAG",
        message: `Dispatched ${cc.criterion.criterion_id} (${cc.criterion.entity}) to Milvus vector retrieval (${result.trace.embedding_provider}).`,
        detail: cc.serialized_nlp || cc.criterion.raw_text,
      });
    }
  });

  const totalConflicts = result.patients.reduce((acc, p) => acc + p.conflict_count, 0);
  if (totalConflicts > 0) {
    logs.push({
      id: "log-conflicts",
      timestamp: ts(Math.round(elapsedMs * 0.88)),
      level: "WARN",
      stage: "RECONCILIATION",
      message: `Detected ${totalConflicts} cross-source conflict(s) between Neo4j structured records and Milvus unstructured notes. Flagged for physician adjudication.`,
    });
  }

  result.trace.notes.forEach((note, i) => {
    logs.push({
      id: `log-note-${i}`,
      timestamp: ts(Math.round(elapsedMs * 0.92)),
      level: "INFO",
      stage: "PIPELINE_NOTE",
      message: note,
    });
  });

  logs.push({
    id: "log-done",
    timestamp: ts(elapsedMs),
    level: "DONE",
    stage: "COMPLETE",
    message: `Pipeline finished in ${elapsedMs}ms — ${result.patients.length} patient(s) shortlisted across ${result.trace.deployment_mode} mode.`,
  });

  return logs;
}
