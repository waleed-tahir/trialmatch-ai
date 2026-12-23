import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  ClipboardList,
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
import {
  DOCTOR_MAPPING_OPTIONS,
  derivePrimaryConditions,
  formatCategoryLabel,
  getHighlightTerms,
  sanitizeClinicalText,
} from "../utils/clinical";
import {
  DecisionPill,
  DoctorCriterionBadge,
  DoctorMappingBadge,
  HighlightedText,
  OverallStatusBadge,
  ViewPdfButton,
} from "./badges";

interface DoctorPatientReviewProps {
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

export function DoctorPatientReview({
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
}: DoctorPatientReviewProps) {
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

  const inclusionCriteria = useMemo(
    () => patient.criteria_results.filter((c) => c.type === "INCLUSION"),
    [patient.criteria_results]
  );
  const exclusionCriteria = useMemo(
    () => patient.criteria_results.filter((c) => c.type === "EXCLUSION"),
    [patient.criteria_results]
  );

  const summaryCounts = useMemo(() => {
    const eligible = patient.criteria_results.filter(
      (c) =>
        (c.type === "INCLUSION" && c.status === "MATCH") ||
        (c.type === "EXCLUSION" && c.status === "NO_MATCH")
    ).length;
    const conflicts = patient.criteria_results.filter((c) => c.status === "CONFLICT").length;
    const pending = patient.criteria_results.filter((c) => c.status === "INSUFFICIENT_DATA").length;
    const notMet = patient.criteria_results.length - eligible - conflicts - pending;
    return { eligible, conflicts, pending, notMet };
  }, [patient]);

  function handleAction(next: PhysicianDecision, label: string) {
    onDecision(patient.patient_id, next);
    setFeedback(`Saved locally: ${label} for ${patient.patient_name} (${patient.patient_id}).`);
    setTimeout(() => setFeedback(null), 4000);
  }

  async function handleRerun(criterionId: string) {
    await onRerunStatement(patient.patient_id, criterionId);
    setFeedback(`Statement ${criterionId} re-evaluated against current patient records.`);
    setTimeout(() => setFeedback(null), 4000);
  }

  const highlightTerms = selectedCrit
    ? getHighlightTerms(selectedCrit.entity, selectedCrit.raw_text)
    : [];

  const getKey = (cid: string) => `${patient.patient_id}:${cid}`;

  const renderChecklistGroup = (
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
                        {formatCategoryLabel(cr.category)}
                      </span>
                      <DoctorMappingBadge tag={effectiveTag} overridden={isOverridden} />
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  <DoctorCriterionBadge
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
                    <RefreshCw className={`h-3 w-3 ${isRunning ? "animate-spin text-[#0088CA]" : ""}`} />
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

  return (
    <div className="space-y-4">
      {/* Breadcrumb & Patient Title Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="text-xs text-[#64748B]">
            Patient Review <span className="mx-1">/</span> {patient.patient_id}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h2 className="text-xl font-bold tracking-tight text-[#1E293B]">
              {patient.patient_id} · {patient.age} {patient.gender.charAt(0).toUpperCase()} ·{" "}
              {derivePrimaryConditions(patient)}
            </h2>
            <OverallStatusBadge
              status={patient.overall_eligibility}
              mode="doctor"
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
          Back to Patient Cohort
        </button>
      </div>

      {/* Main Split-Pane Layout */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left: Grouped Inclusion & Exclusion Statements Checklist */}
        <section className="min-w-0 overflow-hidden rounded-xl border border-[#E2E8F0] bg-white lg:col-span-5 xl:col-span-4">
          <div className="border-b border-[#E2E8F0] px-5 py-4">
            <h3 className="text-[14px] font-semibold text-[#1E293B]">
              Individual Statement Results ({patient.patient_id})
            </h3>
            <p className="mt-0.5 text-xs text-[#5C6B73]">
              {patient.criteria_results.length} statements · {summaryCounts.eligible} Eligible,{" "}
              {summaryCounts.pending} Pending, {summaryCounts.conflicts} Conflict
              {summaryCounts.conflicts === 1 ? "" : "s"}, {Math.max(0, summaryCounts.notMet)} Not Met
            </p>
          </div>

          <div className="max-h-[680px] divide-y divide-[#E2E8F0] overflow-y-auto">
            {renderChecklistGroup("Inclusion Statements", inclusionCriteria, "inclusion")}
            {renderChecklistGroup("Exclusion Statements", exclusionCriteria, "exclusion")}
          </div>
        </section>

        {/* Right: Statement Result, Remapping, Re-run & Evidence */}
        <section className="flex min-w-0 flex-col gap-4 lg:col-span-7 xl:col-span-8">
          {!selectedCrit ? (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#5C6B73]">
              Select a clinical statement from the checklist to inspect supporting records.
            </div>
          ) : (
            <>
              {/* Statement Header Card with Inline Mapping Override & Re-run Button */}
              <div className="rounded-xl border border-[#E2E8F0] bg-white px-5 py-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-[#5C6B73]">
                      <span className="font-mono text-[#1E293B]">{selectedCrit.criterion_id}</span>
                      <span>·</span>
                      <span>
                        {selectedCrit.type === "INCLUSION"
                          ? "Inclusion Statement"
                          : "Exclusion Statement"}
                      </span>
                      <span>·</span>
                      <span>{formatCategoryLabel(selectedCrit.category)}</span>
                      <DoctorCriterionBadge
                        status={selectedCrit.status}
                        isExclusion={selectedCrit.type === "EXCLUSION"}
                      />
                      {selectedRerunTime && (
                        <span className="rounded bg-[#F0FDF4] px-2 py-0.5 text-[10.5px] font-medium text-[#15803D]">
                          Re-run at {selectedRerunTime}
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 text-[14px] font-medium leading-snug text-[#1E293B]">
                      {selectedCrit.raw_text}
                    </p>
                  </div>

                  <button
                    type="button"
                    disabled={selectedRunning}
                    onClick={() => handleRerun(selectedCrit.criterion_id)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-[#0088CA] bg-[#F0F9FF] px-3.5 py-2 text-xs font-semibold text-[#006BA1] transition-colors hover:bg-[#E0F2FE] disabled:opacity-60"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${selectedRunning ? "animate-spin" : ""}`} />
                    {selectedRunning ? "Re-running..." : "Re-run Statement"}
                  </button>
                </div>

                {/* Inline Record Source Mapping */}
                <div className="mt-3 flex flex-wrap items-center gap-2.5 border-t border-[#F1F5F9] pt-3">
                  <span className="text-[11.5px] font-medium text-[#5C6B73]">
                    Record Source Mapping:
                  </span>
                  <select
                    aria-label={`Change record source for ${selectedCrit.criterion_id}`}
                    value={selectedEffectiveTag}
                    onChange={(e) =>
                      onSetMapping(selectedCrit.criterion_id, e.target.value as RoutingTag)
                    }
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium focus:border-[#0088CA] focus:outline-none ${
                      selectedOverridden
                        ? "border-[#F59E0B] bg-[#FFFBEB] text-[#92400E]"
                        : "border-[#CBD5E1] bg-white text-[#333333]"
                    }`}
                  >
                    {DOCTOR_MAPPING_OPTIONS.map((opt) => (
                      <option key={opt.tag} value={opt.tag}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                  {selectedOverridden && (
                    <>
                      <span className="rounded border border-[#F59E0B]/60 bg-[#FEF3C7] px-2 py-0.5 text-[10.5px] font-semibold text-[#B45309]">
                        Manual Override
                      </span>
                      <button
                        type="button"
                        onClick={() => onResetMapping(selectedCrit.criterion_id)}
                        className="inline-flex items-center gap-1 text-[11px] font-medium text-[#0088CA] hover:text-[#006BA1]"
                      >
                        <RotateCcw className="h-3 w-3" />
                        Reset
                      </button>
                    </>
                  )}
                </div>
              </div>

              {/* Discrepancy Callout */}
              {selectedCrit.status === "CONFLICT" && (
                <div className="flex items-start gap-3 rounded-xl border border-[#F59E0B] bg-[#FEF3C7]/70 px-5 py-4">
                  <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[#D97706]" />
                  <div className="min-w-0">
                    <h4 className="text-sm font-semibold text-[#92400E]">
                      Clinical Discrepancy Found — {selectedCrit.criterion_id}: {selectedCrit.entity}
                    </h4>
                    <p className="mt-1 text-[13px] leading-relaxed text-[#78350F]">
                      {sanitizeClinicalText(
                        selectedCrit.conflict_explanation ||
                          "The patient's structured medical chart and recent clinical notes show conflicting information for this statement. Physician verification is recommended."
                      )}
                    </p>
                  </div>
                </div>
              )}

              {/* Side-by-Side Structured Chart vs Clinical Notes & Imaging */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {/* Structured Medical Chart */}
                <div className="flex min-w-0 flex-col rounded-xl border border-[#E2E8F0] bg-white p-5">
                  <div className="flex items-center gap-2">
                    <ClipboardList className="h-4 w-4 text-[#0088CA]" />
                    <h4 className="text-[14.5px] font-semibold text-[#1E293B]">
                      Structured Medical Chart
                    </h4>
                  </div>
                  <span className="mt-1.5 inline-flex w-fit items-center rounded-md border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[11px] font-medium text-[#5C6B73]">
                    Source: Electronic Health Record
                  </span>

                  {selectedCrit.structured_evidence ? (
                    <div className="mt-4 flex flex-1 flex-col gap-3 text-[13px]">
                      <div className="break-words rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 text-[#333333]">
                        {sanitizeClinicalText(selectedCrit.structured_evidence.explanation)}
                      </div>

                      {selectedCrit.structured_evidence.observed_values.length > 0 && (
                        <div>
                          <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">
                            Recorded Chart Values
                          </div>
                          <ul className="space-y-1.5">
                            {selectedCrit.structured_evidence.observed_values.map((val, idx) => (
                              <li
                                key={idx}
                                className="break-words rounded-md border border-[#E2E8F0] bg-white px-3 py-2 text-xs text-[#1E293B]"
                              >
                                {String(val)}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      <div className="mt-auto rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs text-[#475569]">
                        <span className="font-semibold text-[#1E293B]">Chart Finding:</span>{" "}
                        {selectedCrit.structured_evidence.status === "MATCH"
                          ? "Condition or value documented in chart."
                          : selectedCrit.structured_evidence.status === "NO_MATCH"
                          ? "Not recorded in structured chart history."
                          : "Additional chart records needed."}
                      </div>
                    </div>
                  ) : (
                    <div className="mt-4 rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-4 text-xs text-[#5C6B73]">
                      No structured chart entry applies directly to this clinical statement. See
                      supporting physician notes and imaging on the right.
                    </div>
                  )}
                </div>

                {/* Clinical Notes & Imaging */}
                <div
                  ref={evidenceCardRef}
                  className={`flex min-w-0 flex-col rounded-xl border bg-white p-5 transition-shadow duration-300 ${
                    focusPulse
                      ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                      : "border-[#E2E8F0]"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <FileText className="h-4 w-4 text-[#0088CA]" />
                      <h4 className="text-[14.5px] font-semibold text-[#1E293B]">
                        Clinical Notes &amp; Imaging
                      </h4>
                    </div>
                  </div>
                  <span className="mt-1.5 inline-flex w-fit items-center rounded-md border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[11px] font-medium text-[#5C6B73]">
                    Source: Physician Notes &amp; Reports
                  </span>

                  {selectedCrit.unstructured_evidence ? (
                    <div className="mt-4 flex flex-1 flex-col gap-3">
                      {selectedCrit.unstructured_evidence.quoted_snippets.length > 0 ? (
                        selectedCrit.unstructured_evidence.quoted_snippets.map((sn, i) => {
                          const docId =
                            sn.doc_id ||
                            selectedCrit.unstructured_evidence?.retrieved_chunks?.[0]?.doc_id;
                          return (
                            <div
                              key={i}
                              ref={i === 0 ? firstSourceRef : undefined}
                              className={`break-words rounded-lg border bg-white p-3.5 transition-shadow duration-300 ${
                                i === 0 && focusPulse
                                  ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                                  : "border-[#E2E8F0]"
                              }`}
                            >
                              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                                <span className="text-xs font-semibold text-[#1E293B]">
                                  {sn.doc_type || "Clinical Note"} · {sn.doc_date || "Recent"}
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
                              <p className="text-[12.5px] leading-relaxed text-[#333333]">
                                &ldquo;
                                <HighlightedText text={sn.excerpt || ""} terms={highlightTerms} />
                                &rdquo;
                              </p>
                            </div>
                          );
                        })
                      ) : selectedCrit.unstructured_evidence.retrieved_chunks.length > 0 ? (
                        selectedCrit.unstructured_evidence.retrieved_chunks.map((ch, i) => (
                          <div
                            key={ch.chunk_id}
                            ref={i === 0 ? firstSourceRef : undefined}
                            className={`break-words rounded-lg border bg-white p-3.5 transition-shadow duration-300 ${
                              i === 0 && focusPulse
                                ? "border-[#0088CA] ring-2 ring-[#0088CA]/50"
                                : "border-[#E2E8F0]"
                            }`}
                          >
                            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                              <span className="text-xs font-semibold text-[#1E293B]">
                                {ch.doc_type} · {ch.doc_date}
                              </span>
                              <div className="flex flex-wrap items-center gap-1.5">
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
                            <p className="text-[12.5px] leading-relaxed text-[#333333]">
                              <HighlightedText text={ch.chunk_text} terms={highlightTerms} />
                            </p>
                          </div>
                        ))
                      ) : (
                        <div className="rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-4 text-xs text-[#5C6B73]">
                          No relevant excerpts were found in recent clinical notes or imaging reports.
                        </div>
                      )}

                      <div className="mt-auto break-words rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs text-[#475569]">
                        <span className="font-semibold text-[#1E293B]">Notes Summary:</span>{" "}
                        {sanitizeClinicalText(selectedCrit.unstructured_evidence.reasoning)}
                      </div>
                    </div>
                  ) : (
                    <div className="mt-4 rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-4 text-xs text-[#5C6B73]">
                      Verified directly from the patient&apos;s structured medical chart. No
                      additional narrative note review was required.
                    </div>
                  )}
                </div>
              </div>

              {/* Feedback Toast */}
              {feedback && (
                <div className="rounded-lg border border-[#BBF7D0] bg-[#F0FDF4] px-4 py-2 text-xs font-medium text-[#15803D]">
                  {feedback}
                </div>
              )}

              {/* Bottom Physician Action Bar */}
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
