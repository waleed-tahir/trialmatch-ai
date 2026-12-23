import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  Database,
  FileText,
  FlaskConical,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import type {
  PatientMatchResult,
  PhysicianDecision,
  ReconciledCriterion,
  RoutingTag,
} from "../types";
import { derivePrimaryConditions, getHighlightTerms } from "../utils/clinical";
import {
  AdminCriterionBadge,
  DecisionPill,
  HighlightedText,
  OverallStatusBadge,
  RoutingTagBadge,
  ViewPdfButton,
} from "./badges";

interface AdminReconciliationProps {
  patient: PatientMatchResult;
  decision?: PhysicianDecision;
  onDecision: (patientId: string, decision: PhysicianDecision) => void;
  mappingOverrides: Record<string, RoutingTag>;
  onSetMapping: (criterionId: string, nextTag: RoutingTag) => void;
  onResetMapping: (criterionId: string) => void;
  rerunningKeys: Record<string, boolean>;
  rerunTimes: Record<string, string>;
  onRerunStatement: (patientId: string, criterionId: string) => Promise<void>;
  onOpenPdf?: (docId: string, docType?: string, docDate?: string) => void;
  onBack: () => void;
}

const ROUTING_OPTIONS: RoutingTag[] = ["BASE_PRESCREEN", "STRUCTURED", "UNSTRUCTURED"];

export function AdminReconciliation({
  patient,
  decision,
  onDecision,
  mappingOverrides,
  onSetMapping,
  onResetMapping,
  rerunningKeys,
  rerunTimes,
  onRerunStatement,
  onOpenPdf,
  onBack,
}: AdminReconciliationProps) {
  const defaultCriterionId = useMemo(() => {
    const conflict = patient.criteria_results.find((c) => c.status === "CONFLICT");
    return conflict?.criterion_id ?? patient.criteria_results[0]?.criterion_id ?? null;
  }, [patient]);

  const [selectedCritId, setSelectedCritId] = useState<string | null>(defaultCriterionId);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [focusPulse, setFocusPulse] = useState(false);
  const evidenceCardRef = useRef<HTMLDivElement>(null);
  const firstSourceRef = useRef<HTMLDivElement>(null);
  const pulseTimerRef = useRef<number | null>(null);

  useEffect(() => {
    setSelectedCritId(defaultCriterionId);
    setFeedback(null);
    setFocusPulse(false);
  }, [patient.patient_id, defaultCriterionId]);

  useEffect(() => {
    return () => {
      if (pulseTimerRef.current) window.clearTimeout(pulseTimerRef.current);
    };
  }, []);

  function handleSelectCriterion(criterionId: string) {
    setSelectedCritId(criterionId);
    setFocusPulse(true);
    if (pulseTimerRef.current) window.clearTimeout(pulseTimerRef.current);
    pulseTimerRef.current = window.setTimeout(() => setFocusPulse(false), 1200);
    window.setTimeout(() => {
      const target = firstSourceRef.current ?? evidenceCardRef.current;
      target?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  }

  const selectedCrit =
    patient.criteria_results.find((c) => c.criterion_id === selectedCritId) ??
    patient.criteria_results[0] ??
    null;

  const stats = useMemo(() => {
    const match = patient.criteria_results.filter((c) => c.status === "MATCH").length;
    const insuf = patient.criteria_results.filter((c) => c.status === "INSUFFICIENT_DATA").length;
    const conflict = patient.criteria_results.filter((c) => c.status === "CONFLICT").length;
    const noMatch = patient.criteria_results.filter((c) => c.status === "NO_MATCH").length;
    return { match, insuf, conflict, noMatch };
  }, [patient]);

  function handleAction(next: PhysicianDecision, label: string) {
    onDecision(patient.patient_id, next);
    setFeedback(`Adjudication stored: ${label} (${patient.patient_id}).`);
    setTimeout(() => setFeedback(null), 4000);
  }

  async function handleRerun(criterionId: string) {
    await onRerunStatement(patient.patient_id, criterionId);
    setFeedback(`Re-executed criterion ${criterionId} for ${patient.patient_id}.`);
    setTimeout(() => setFeedback(null), 4000);
  }

  const getKey = (cid: string) => `${patient.patient_id}:${cid}`;

  const inclusionCriteria = useMemo(
    () => patient.criteria_results.filter((c) => c.type === "INCLUSION"),
    [patient.criteria_results]
  );
  const exclusionCriteria = useMemo(
    () => patient.criteria_results.filter((c) => c.type === "EXCLUSION"),
    [patient.criteria_results]
  );

  const renderGroup = (
    label: string,
    items: ReconciledCriterion[],
    kind: "inclusion" | "exclusion"
  ) => {
    if (items.length === 0) return null;
    const isInc = kind === "inclusion";
    return (
      <div>
        <div className="flex items-center justify-between bg-[#F8FAFC] px-4 py-2 text-[10.5px] font-semibold uppercase tracking-wider text-[#475569]">
          <span className="flex items-center gap-1.5">
            {isInc ? (
              <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" />
            ) : (
              <ShieldAlert className="h-3.5 w-3.5 text-[#DC2626]" />
            )}
            {label} ({items.length})
          </span>
        </div>
        <div className="divide-y divide-[#F1F5F9]">
          {items.map((cr) => {
            const active = selectedCrit?.criterion_id === cr.criterion_id;
            const isConflict = cr.status === "CONFLICT";
            const effectiveTag = mappingOverrides[cr.criterion_id] ?? cr.routing_tag;
            const isOverridden = Object.prototype.hasOwnProperty.call(
              mappingOverrides,
              cr.criterion_id
            );
            const isRunning = Boolean(rerunningKeys[getKey(cr.criterion_id)]);
            return (
              <div
                key={cr.criterion_id}
                onClick={() => handleSelectCriterion(cr.criterion_id)}
                className={`flex cursor-pointer items-center justify-between gap-2 px-4 py-3 text-left transition-colors ${
                  active
                    ? isConflict
                      ? "border-l-4 border-l-[#D97706] bg-[#FFFBEB]"
                      : "border-l-4 border-l-[#0088CA] bg-[#F0F9FF]"
                    : "hover:bg-[#F8FAFC]"
                }`}
              >
                <div className="flex min-w-0 flex-1 items-start gap-2.5">
                  <span className="mt-0.5 shrink-0 font-mono text-[11px] font-semibold text-[#5C6B73]">
                    {cr.criterion_id}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-[13px] font-medium text-[#1E293B]">
                      {cr.entity}
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-1.5">
                      <span className="text-[10px] font-medium uppercase tracking-wide text-[#64748B]">
                        {cr.category}
                      </span>
                      <RoutingTagBadge
                        tag={effectiveTag}
                        escalated={cr.escalated}
                        overridden={isOverridden}
                      />
                    </div>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <AdminCriterionBadge
                    status={cr.status}
                    isExclusion={cr.type === "EXCLUSION"}
                  />
                  <button
                    type="button"
                    title={`Re-run ${cr.criterion_id}`}
                    disabled={isRunning}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRerun(cr.criterion_id);
                    }}
                    className="inline-flex h-6 w-6 items-center justify-center rounded border border-[#E2E8F0] bg-white text-[#64748B] transition-colors hover:border-[#0088CA] hover:text-[#0088CA] disabled:opacity-60"
                  >
                    <RefreshCw
                      className={`h-3 w-3 ${isRunning ? "animate-spin text-[#0088CA]" : ""}`}
                    />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  const selectedKey = selectedCrit ? getKey(selectedCrit.criterion_id) : "";
  const selectedRunning = Boolean(selectedKey && rerunningKeys[selectedKey]);
  const selectedRerunTime = selectedKey ? rerunTimes[selectedKey] : undefined;
  const selectedEffectiveTag = selectedCrit
    ? mappingOverrides[selectedCrit.criterion_id] ?? selectedCrit.routing_tag
    : "UNSTRUCTURED";
  const selectedOverridden = selectedCrit
    ? Object.prototype.hasOwnProperty.call(mappingOverrides, selectedCrit.criterion_id)
    : false;

  const highlightTerms = selectedCrit
    ? getHighlightTerms(selectedCrit.entity, selectedCrit.raw_text)
    : [];

  return (
    <div className="space-y-4">
      {/* Breadcrumb & Title Header (Screenshot 3) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-xs text-[#64748B]">
            Patient Reconciliation <span className="mx-1">/</span> {patient.patient_id}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h2 className="text-xl font-bold tracking-tight text-[#1E293B]">
              {patient.patient_id} · {patient.age} {patient.gender.charAt(0).toUpperCase()} ·{" "}
              {derivePrimaryConditions(patient)}
            </h2>
            <OverallStatusBadge
              status={patient.overall_eligibility}
              mode="admin"
              conflictCount={patient.conflict_count}
            />
            {decision && <DecisionPill decision={decision} />}
          </div>
        </div>

        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-1.5 text-xs font-medium text-[#333333] transition-colors hover:bg-[#F8FAFC]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Shortlisted Cohort
        </button>
      </div>

      {/* Split-Pane Layout (Screenshot 3) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left: Criterion Checklist */}
        <section className="min-w-0 overflow-hidden rounded-xl border border-[#E2E8F0] bg-white lg:col-span-5 xl:col-span-4">
          <div className="border-b border-[#E2E8F0] px-5 py-4">
            <h3 className="text-[14px] font-semibold text-[#1E293B]">
              Criterion Checklist ({patient.patient_id})
            </h3>
            <p className="mt-0.5 text-xs text-[#5C6B73]">
              {patient.criteria_results.length} criteria evaluated · {stats.match} Match,{" "}
              {stats.insuf} Insufficient, {stats.conflict} Conflict
              {stats.conflict === 1 ? "" : "s"}, {stats.noMatch} No Match
            </p>
          </div>

          <div className="max-h-[680px] divide-y divide-[#E2E8F0] overflow-y-auto">
            {renderGroup("Inclusion Statements", inclusionCriteria, "inclusion")}
            {renderGroup("Exclusion Statements", exclusionCriteria, "exclusion")}
          </div>
        </section>

        {/* Right: Conflict Callout & Dual Evidence */}
        <section className="flex min-w-0 flex-col gap-4 lg:col-span-7 xl:col-span-8">
          {!selectedCrit ? (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#5C6B73]">
              Select a criterion from the checklist to inspect Neo4j and Milvus evidence.
            </div>
          ) : (
            <>
              {/* Criterion Control Bar: Routing Override & Re-run */}
              <div className="rounded-xl border border-[#E2E8F0] bg-white px-5 py-3.5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-[#5C6B73]">
                      <span className="font-mono font-semibold text-[#1E293B]">
                        {selectedCrit.criterion_id}
                      </span>
                      <span>· {selectedCrit.type} · {selectedCrit.category}</span>
                      <RoutingTagBadge
                        tag={selectedEffectiveTag}
                        escalated={selectedCrit.escalated}
                        overridden={selectedOverridden}
                      />
                      {selectedRerunTime && (
                        <span className="rounded bg-[#F0FDF4] px-2 py-0.5 text-[10.5px] font-medium text-[#15803D]">
                          Re-run at {selectedRerunTime}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-[13.5px] font-medium text-[#1E293B]">
                      {selectedCrit.raw_text}
                    </p>
                  </div>

                  <button
                    type="button"
                    disabled={selectedRunning}
                    onClick={() => handleRerun(selectedCrit.criterion_id)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-[#0088CA] bg-[#F0F9FF] px-3 py-1.5 text-xs font-semibold text-[#006BA1] transition-colors hover:bg-[#E0F2FE] disabled:opacity-60"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${selectedRunning ? "animate-spin" : ""}`} />
                    {selectedRunning ? "Re-running..." : "Re-run Statement"}
                  </button>
                </div>

                <div className="mt-2.5 flex flex-wrap items-center gap-2 border-t border-[#F1F5F9] pt-2.5 text-xs">
                  <span className="font-medium text-[#5C6B73]">Route Override:</span>
                  <select
                    aria-label={`Routing override for ${selectedCrit.criterion_id}`}
                    value={selectedEffectiveTag}
                    onChange={(e) =>
                      onSetMapping(selectedCrit.criterion_id, e.target.value as RoutingTag)
                    }
                    className="rounded border border-[#CBD5E1] bg-white px-2 py-1 font-mono text-[11px] font-medium text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
                  >
                    {ROUTING_OPTIONS.map((tag) => (
                      <option key={tag} value={tag}>
                        {tag}
                      </option>
                    ))}
                  </select>
                  {selectedOverridden && (
                    <button
                      type="button"
                      onClick={() => onResetMapping(selectedCrit.criterion_id)}
                      className="inline-flex items-center gap-1 text-[11px] font-medium text-[#0088CA] hover:text-[#006BA1]"
                    >
                      <RotateCcw className="h-3 w-3" />
                      Reset ({selectedCrit.routing_tag})
                    </button>
                  )}
                </div>
              </div>
              {/* Cross-Source Conflict Callout */}
              {selectedCrit.status === "CONFLICT" && (
                <div className="flex items-start gap-3 rounded-xl border border-[#F59E0B] bg-[#FEF3C7]/75 px-5 py-4">
                  <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#D97706]" />
                  <div>
                    <h4 className="text-sm font-semibold text-[#92400E]">
                      Cross-Source Conflict Detected — {selectedCrit.criterion_id}:{" "}
                      {selectedCrit.entity}
                    </h4>
                    <p className="mt-1 text-[13px] leading-relaxed text-[#78350F]">
                      {selectedCrit.conflict_explanation ||
                        "Structured Neo4j graph records and Milvus unstructured clinical notes returned conflicting assessments."}
                    </p>
                  </div>
                </div>
              )}

              {/* Side-by-Side Evidence Cards */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {/* Structured Evidence (Neo4j Graph) */}
                <div className="flex flex-col rounded-xl border border-[#E2E8F0] bg-white p-5">
                  <div className="flex items-center gap-2">
                    <Database className="h-4 w-4 text-[#0088CA]" />
                    <h4 className="text-[14.5px] font-semibold text-[#1E293B]">
                      Structured Evidence (Neo4j Graph)
                    </h4>
                  </div>
                  <span className="mt-1.5 inline-flex w-fit items-center rounded-md border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[11px] font-medium text-[#5C6B73]">
                    Source: {selectedCrit.structured_evidence?.source || "Neo4j Graph DB"}
                  </span>

                  {selectedCrit.structured_evidence ? (
                    <div className="mt-3.5 flex flex-1 flex-col gap-3">
                      {selectedCrit.structured_evidence.cypher_query && (
                        <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 font-mono text-[11px] leading-relaxed text-[#1E293B]">
                          {selectedCrit.structured_evidence.cypher_query}
                        </pre>
                      )}

                      <div className="space-y-2 text-[12.5px]">
                        <div className="flex gap-2">
                          <span className="w-28 shrink-0 text-[#64748B]">Query Status:</span>
                          <span className="font-medium text-[#1E293B]">
                            {selectedCrit.structured_evidence.status}
                          </span>
                        </div>
                        <div className="flex gap-2">
                          <span className="w-28 shrink-0 text-[#64748B]">Observed:</span>
                          <span className="font-mono text-[11.5px] text-[#1E293B]">
                            {selectedCrit.structured_evidence.observed_values.length > 0
                              ? selectedCrit.structured_evidence.observed_values
                                  .map(String)
                                  .join(" | ")
                              : "0 matching records"}
                          </span>
                        </div>
                        <div className="flex gap-2">
                          <span className="w-28 shrink-0 text-[#64748B]">Explanation:</span>
                          <span className="text-[#333333]">
                            {selectedCrit.structured_evidence.explanation}
                          </span>
                        </div>
                      </div>

                      <div className="mt-auto rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs text-[#475569]">
                        <span className="font-semibold text-[#1E293B]">Neo4j Assessment:</span>{" "}
                        {selectedCrit.structured_evidence.status}
                      </div>
                    </div>
                  ) : (
                    <div className="mt-4 rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-4 text-xs text-[#64748B]">
                      Not queried in Neo4j (routing tag:{" "}
                      <span className="font-mono">{selectedCrit.routing_tag}</span>).
                    </div>
                  )}
                </div>

                {/* Unstructured Evidence (Milvus RAG + LLM) */}
                <div
                  ref={evidenceCardRef}
                  className={`flex flex-col rounded-xl border bg-white p-5 transition-shadow duration-300 ${
                    focusPulse
                      ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                      : "border-[#E2E8F0]"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-[#6D28D9]" />
                    <h4 className="text-[14.5px] font-semibold text-[#1E293B]">
                      Unstructured Evidence (Milvus RAG + LLM)
                    </h4>
                  </div>
                  <span className="mt-1.5 inline-flex w-fit items-center rounded-md border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[11px] font-medium text-[#5C6B73]">
                    Source: {selectedCrit.unstructured_evidence?.source || "Milvus Vector DB + LLM"}
                  </span>

                  {selectedCrit.unstructured_evidence ? (
                    <div className="mt-3.5 flex flex-1 flex-col gap-3">
                      {selectedCrit.unstructured_evidence.quoted_snippets.length > 0 ? (
                        selectedCrit.unstructured_evidence.quoted_snippets.map((sn, idx) => {
                          const docId =
                            sn.doc_id ||
                            selectedCrit.unstructured_evidence?.retrieved_chunks?.[0]?.doc_id;
                          return (
                            <div
                              key={idx}
                              ref={idx === 0 ? firstSourceRef : undefined}
                              className={`rounded-lg border bg-white p-3.5 transition-shadow duration-300 ${
                                idx === 0 && focusPulse
                                  ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                                  : "border-[#E2E8F0]"
                              }`}
                            >
                              <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                                <span className="text-xs font-semibold text-[#1E293B]">
                                  {sn.doc_id || "DOC"} · {sn.doc_type || "Note"} ·{" "}
                                  {sn.doc_date || "Date N/A"}
                                </span>
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <ViewPdfButton
                                    docId={docId}
                                    onOpenPdf={
                                      onOpenPdf
                                        ? (id) => onOpenPdf(id, sn.doc_type, sn.doc_date)
                                        : undefined
                                    }
                                  />
                                </div>
                              </div>
                              <p className="text-[12px] leading-relaxed text-[#333333]">
                                <HighlightedText text={sn.excerpt || ""} terms={highlightTerms} />
                              </p>
                            </div>
                          );
                        })
                      ) : selectedCrit.unstructured_evidence.retrieved_chunks.length > 0 ? (
                        selectedCrit.unstructured_evidence.retrieved_chunks.map((ch, idx) => (
                          <div
                            key={ch.chunk_id}
                            ref={idx === 0 ? firstSourceRef : undefined}
                            className={`rounded-lg border bg-white p-3.5 transition-shadow duration-300 ${
                              idx === 0 && focusPulse
                                ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                                : "border-[#E2E8F0]"
                            }`}
                          >
                            <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-[#1E293B]">
                              <span>
                                {ch.doc_id} · {ch.doc_type} · {ch.doc_date}
                              </span>
                              <div className="flex flex-wrap items-center gap-1.5">
                                {typeof ch.score === "number" && (
                                  <span className="font-mono text-[10px] font-normal text-[#64748B]">
                                    sim: {ch.score.toFixed(3)}
                                  </span>
                                )}
                                <ViewPdfButton
                                  docId={ch.doc_id}
                                  onOpenPdf={
                                    onOpenPdf
                                      ? (id) => onOpenPdf(id, ch.doc_type, ch.doc_date)
                                      : undefined
                                  }
                                />
                              </div>
                            </div>
                            <p className="text-[12px] leading-relaxed text-[#333333]">
                              <HighlightedText text={ch.chunk_text} terms={highlightTerms} />
                            </p>
                          </div>
                        ))
                      ) : (
                        <div className="rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-3.5 text-xs text-[#64748B]">
                          No matching narrative chunks returned from Milvus.
                        </div>
                      )}

                      <div className="mt-auto rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs">
                        <div className="font-semibold text-[#1E293B]">
                          LLM Verdict: {selectedCrit.unstructured_evidence.status} (
                          {selectedCrit.unstructured_evidence.confidence.toFixed(2)} confidence)
                        </div>
                        <p className="mt-1 text-[#475569]">
                          <span className="font-medium text-[#334155]">Reasoning:</span>{" "}
                          {selectedCrit.unstructured_evidence.reasoning}
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="mt-4 rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-4 text-xs text-[#64748B]">
                      Resolved deterministically from structured Neo4j graph; RAG cross-check was
                      not invoked.
                    </div>
                  )}
                </div>
              </div>

              {feedback && (
                <div className="rounded-lg border border-[#BBF7D0] bg-[#F0FDF4] px-4 py-2 text-xs font-medium text-[#15803D]">
                  {feedback}
                </div>
              )}

              {/* Bottom Adjudication Action Bar */}
              <div className="flex flex-wrap items-center justify-end gap-2.5 pt-1">
                <button
                  type="button"
                  onClick={() => handleAction("LAB_REQUESTED", "Lab Verification Requested")}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-4 py-2 text-xs font-semibold transition-colors ${
                    decision === "LAB_REQUESTED"
                      ? "border-[#0088CA] bg-[#E0F2FE] text-[#006BA1]"
                      : "border-[#CBD5E1] bg-white text-[#333333] hover:bg-[#F8FAFC]"
                  }`}
                >
                  <FlaskConical className="h-3.5 w-3.5" />
                  Request Lab Verification
                </button>
                <button
                  type="button"
                  onClick={() => handleAction("EXCLUDED", "Patient Excluded")}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-4 py-2 text-xs font-semibold transition-colors ${
                    decision === "EXCLUDED"
                      ? "border-[#DC2626] bg-[#FEE2E2] text-[#B91C1C]"
                      : "border-[#FCA5A5] bg-white text-[#DC2626] hover:bg-[#FEF2F2]"
                  }`}
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Exclude Patient
                </button>
                <button
                  type="button"
                  onClick={() => handleAction("CONFIRMED_ELIGIBLE", "Patient Confirmed Eligible")}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold text-white transition-colors ${
                    decision === "CONFIRMED_ELIGIBLE"
                      ? "bg-[#15803D] hover:bg-[#166534]"
                      : "bg-[#0088CA] hover:bg-[#006BA1]"
                  }`}
                >
                  <Check className="h-3.5 w-3.5" />
                  Confirm Eligible
                </button>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
