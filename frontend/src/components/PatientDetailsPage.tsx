import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowLeft,
  ClipboardList,
  Database,
  FileText,
  Loader2,
  Pill,
  Stethoscope,
} from "lucide-react";
import type {
  CriterionStatus,
  PatientMatchResult,
  PatientProfile,
  PhysicianDecision,
  RoutingTag,
  UserRole,
} from "../types";
import {
  computeMatchConfidence,
  computeOverallCriteriaMetPct,
  derivePrimaryConditions,
  formatCategoryLabel,
  sanitizeClinicalText,
} from "../utils/clinical";
import { DecisionPill, OverallStatusBadge } from "./badges";
import { DoctorPatientReview } from "./DoctorPatientReview";
import { AdminReconciliation } from "./AdminReconciliation";
import { PdfViewerModal } from "./PdfViewerModal";
import { PatientEhrProfile } from "./PatientEhrProfile";
import { apiFetchPatientProfile } from "../utils/demoApi";

interface PatientDetailsPageProps {
  role: UserRole;
  patient: PatientMatchResult;
  decision?: PhysicianDecision;
  onDecision: (patientId: string, decision: PhysicianDecision) => void;
  mappingOverrides: Record<string, RoutingTag>;
  onSetMapping: (criterionId: string, nextTag: RoutingTag) => void;
  onResetMapping: (criterionId: string) => void;
  rerunningKeys: Record<string, boolean>;
  rerunTimes: Record<string, string>;
  onRerunStatement: (patientId: string, criterionId: string) => Promise<void>;
  onBack: () => void;
}

type DetailSection = "criteria" | "structured";

interface PdfModalState {
  docId: string;
  docTitle?: string;
  docMeta?: string;
}

export function PatientDetailsPage({
  role,
  patient,
  decision,
  onDecision,
  mappingOverrides,
  onSetMapping,
  onResetMapping,
  rerunningKeys,
  rerunTimes,
  onRerunStatement,
  onBack,
}: PatientDetailsPageProps) {
  const [section, setSection] = useState<DetailSection>("criteria");
  const [pdfModal, setPdfModal] = useState<PdfModalState | null>(null);
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [profileLoading, setProfileLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setProfile(null);
    setProfileLoading(true);
    apiFetchPatientProfile(patient.patient_id)
      .then((data) => {
        if (!cancelled) setProfile(data);
      })
      .catch(() => {
        if (!cancelled) setProfile(null);
      })
      .finally(() => {
        if (!cancelled) setProfileLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [patient.patient_id]);

  const pctInfo = useMemo(() => computeOverallCriteriaMetPct(patient), [patient]);
  const confidence = useMemo(() => computeMatchConfidence(patient), [patient]);

  // Unique documents referenced across criteria, sorted newest-first, for quick PDF opening
  const patientDocs = useMemo(() => {
    const map = new Map<string, { docId: string; docType: string; docDate: string }>();
    for (const cr of patient.criteria_results) {
      const ue = cr.unstructured_evidence;
      if (!ue) continue;
      for (const sn of ue.quoted_snippets || []) {
        if (sn.doc_id && !map.has(sn.doc_id)) {
          map.set(sn.doc_id, {
            docId: sn.doc_id,
            docType: sn.doc_type || "Clinical Note",
            docDate: sn.doc_date || "",
          });
        }
      }
      for (const ch of ue.retrieved_chunks || []) {
        if (ch.doc_id && !map.has(ch.doc_id)) {
          map.set(ch.doc_id, {
            docId: ch.doc_id,
            docType: ch.doc_type || "Clinical Note",
            docDate: ch.doc_date || "",
          });
        }
      }
    }
    return Array.from(map.values()).sort((a, b) =>
      (b.docDate || "").localeCompare(a.docDate || "")
    );
  }, [patient]);

  // Aggregate structured records from all criteria results (Neo4j snapshot)
  const structuredGroups = useMemo(() => {
    const groups: Record<
      string,
      {
        criterionId: string;
        entity: string;
        status: CriterionStatus;
        values: string[];
        explanation: string;
        cypher?: string | null;
      }[]
    > = {};

    for (const cr of patient.criteria_results) {
      if (!cr.structured_evidence) continue;
      const cat = cr.category || "OTHER";
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push({
        criterionId: cr.criterion_id,
        entity: cr.entity,
        status: cr.structured_evidence.status,
        values: cr.structured_evidence.observed_values.map(String),
        explanation: cr.structured_evidence.explanation,
        cypher: cr.structured_evidence.cypher_query,
      });
    }
    return groups;
  }, [patient]);

  const structuredRecordCount = Object.values(structuredGroups).reduce(
    (acc, arr) => acc + arr.length,
    0
  );

  const barColor =
    pctInfo.pct >= 85
      ? "bg-[#16A34A]"
      : pctInfo.pct >= 60
      ? "bg-[#D97706]"
      : "bg-[#DC2626]";

  const getCategoryIcon = (cat: string) => {
    if (cat === "MEDICATION") return <Pill className="h-4 w-4 text-[#7C3AED]" />;
    if (cat === "LAB") return <Activity className="h-4 w-4 text-[#0088CA]" />;
    if (cat === "CONDITION") return <Stethoscope className="h-4 w-4 text-[#DC2626]" />;
    return <ClipboardList className="h-4 w-4 text-[#475569]" />;
  };

  function openPdf(docId: string, docType?: string, docDate?: string) {
    const meta = [docType, docDate].filter(Boolean).join(" · ") || undefined;
    setPdfModal({ docId, docTitle: docType, docMeta: meta });
  }

  return (
    <div className="space-y-4">
      {/* Top Patient Profile Summary Card */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2 text-xs text-[#64748B]">
              <button
                type="button"
                onClick={onBack}
                className="inline-flex items-center gap-1 font-medium text-[#0088CA] hover:text-[#006BA1]"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Shortlisted Patients
              </button>
              <span>/</span>
              <span className="font-mono">{patient.patient_id}</span>
            </div>

            <div className="mt-2 flex flex-wrap items-center gap-2.5">
              <h2 className="text-xl font-bold tracking-tight text-[#1E293B]">
                {patient.patient_name}{" "}
                <span className="font-mono text-sm font-medium text-[#64748B]">
                  ({patient.patient_id})
                </span>
              </h2>
              <OverallStatusBadge
                status={patient.overall_eligibility}
                mode={role}
                conflictCount={patient.conflict_count}
              />
              {decision && <DecisionPill decision={decision} />}
            </div>

            <p className="mt-1 text-xs text-[#5C6B73]">
              {patient.age} years · {patient.gender} · Primary:{" "}
              <strong className="text-[#333333]">{derivePrimaryConditions(patient)}</strong> ·
              Confidence: <strong className="text-[#333333]">{confidence}%</strong>
            </p>
          </div>

          {/* Criteria Met % Mini Summary */}
          <div className="w-full max-w-[260px] rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5">
            <div className="flex items-baseline justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wide text-[#5C6B73]">
                Overall Criteria Met
              </span>
              <span className="text-lg font-bold text-[#1E293B]">{pctInfo.pct}%</span>
            </div>
            <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
              <div
                className={`h-full rounded-full transition-all ${barColor}`}
                style={{ width: `${pctInfo.pct}%` }}
              />
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] text-[#5C6B73]">
              <span>
                Inc:{" "}
                <strong className="text-[#15803D]">
                  {patient.inclusion_matched}/{patient.inclusion_total}
                </strong>
              </span>
              <span>
                Excl:{" "}
                <strong
                  className={
                    patient.exclusions_triggered > 0 ? "text-[#B91C1C]" : "text-[#334155]"
                  }
                >
                  {patient.exclusions_triggered} triggered
                </strong>
              </span>
              <span>
                Conflicts: <strong className="text-[#B45309]">{patient.conflict_count}</strong>
              </span>
            </div>
          </div>
        </div>

        {/* Sub-Navigation Pills + Quick PDF Openers */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1F5F9] pt-4">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setSection("criteria")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                section === "criteria"
                  ? "bg-[#0088CA] text-white"
                  : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#334155] hover:bg-[#F1F5F9]"
              }`}
            >
              <ClipboardList className="h-3.5 w-3.5" />
              Criteria Results &amp; Re-run ({patient.criteria_results.length})
            </button>
            <button
              type="button"
              onClick={() => setSection("structured")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                section === "structured"
                  ? "bg-[#0088CA] text-white"
                  : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#334155] hover:bg-[#F1F5F9]"
              }`}
            >
              <Database className="h-3.5 w-3.5" />
              {role === "doctor"
                ? `Medical Record Summary (${structuredRecordCount})`
                : `Neo4j Patient Profile (${structuredRecordCount})`}
            </button>
          </div>

          {patientDocs.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-medium text-[#64748B]">Source PDFs:</span>
              {patientDocs.map((d) => (
                <button
                  key={d.docId}
                  type="button"
                  onClick={() => openPdf(d.docId, d.docType, d.docDate)}
                  className="inline-flex items-center gap-1 rounded-md border border-[#CBD5E1] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#006BA1] transition-colors hover:border-[#0088CA] hover:bg-[#F0F9FF]"
                >
                  <FileText className="h-3 w-3" />
                  {d.docId}
                </button>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Section 1: Detailed Criteria Results + Per-Statement Re-run */}
      {section === "criteria" &&
        (role === "doctor" ? (
          <DoctorPatientReview
            patient={patient}
            decision={decision}
            onDecision={onDecision}
            mappingOverrides={mappingOverrides}
            onSetMapping={onSetMapping}
            onResetMapping={onResetMapping}
            rerunningKeys={rerunningKeys}
            rerunTimes={rerunTimes}
            onRerunStatement={onRerunStatement}
            onOpenPdf={openPdf}
            onBack={onBack}
          />
        ) : (
          <AdminReconciliation
            patient={patient}
            decision={decision}
            onDecision={onDecision}
            mappingOverrides={mappingOverrides}
            onSetMapping={onSetMapping}
            onResetMapping={onResetMapping}
            rerunningKeys={rerunningKeys}
            rerunTimes={rerunTimes}
            onRerunStatement={onRerunStatement}
            onOpenPdf={openPdf}
            onBack={onBack}
          />
        ))}

      {/* Section 2: Overall Structured Patient Profile (Enriched EHR Profile + Neo4j Queries in Admin) */}
      {section === "structured" && (
        <section className="space-y-4">
          {profileLoading && (
            <div className="flex items-center justify-center gap-2 rounded-xl border border-[#E2E8F0] bg-white p-8 text-sm text-[#5C6B73]">
              <Loader2 className="h-4 w-4 animate-spin text-[#0088CA]" />
              Loading patient medical record profile...
            </div>
          )}

          {!profileLoading && profile && (
            <PatientEhrProfile profile={profile} role={role} />
          )}

          {/* In Admin mode always show Neo4j query observations; in Doctor mode show as fallback if profile API unavailable */}
          {(role === "admin" || (!profileLoading && !profile)) && (
            <>
              <div className="rounded-xl border border-[#E2E8F0] bg-white p-5">
                <h3 className="text-[15px] font-semibold text-[#1E293B]">
                  {role === "doctor"
                    ? "Structured Chart Observations"
                    : "Neo4j Graph Query Observations"}
                </h3>
                <p className="mt-0.5 text-xs text-[#5C6B73]">
                  {role === "doctor"
                    ? "Consolidated observations recorded during protocol evaluation."
                    : "Aggregated nodes, values, and Cypher queries returned from Neo4j for this patient."}
                </p>
              </div>

              {Object.keys(structuredGroups).length === 0 ? (
                <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#5C6B73]">
                  No structured record entries were queried for this patient.
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                  {Object.entries(structuredGroups).map(([cat, items]) => (
                    <div
                      key={cat}
                      className="min-w-0 rounded-xl border border-[#E2E8F0] bg-white p-5"
                    >
                      <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
                        {getCategoryIcon(cat)}
                        <h4 className="text-sm font-semibold text-[#1E293B]">
                          {role === "doctor" ? formatCategoryLabel(cat) : cat} ({items.length})
                        </h4>
                      </div>

                      <div className="mt-3 space-y-3">
                        {items.map((item) => (
                          <div
                            key={item.criterionId}
                            className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-xs font-semibold text-[#1E293B]">
                                <span className="mr-1.5 font-mono text-[#64748B]">
                                  {item.criterionId}
                                </span>
                                {item.entity}
                              </span>
                              <span
                                className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                                  item.status === "MATCH"
                                    ? "bg-[#DCFCE7] text-[#15803D]"
                                    : item.status === "NO_MATCH"
                                    ? "bg-[#FEE2E2] text-[#B91C1C]"
                                    : "bg-[#F1F5F9] text-[#475569]"
                                }`}
                              >
                                {item.status === "MATCH"
                                  ? role === "doctor"
                                    ? "Documented"
                                    : "MATCH"
                                  : item.status === "NO_MATCH"
                                  ? role === "doctor"
                                    ? "Not Found"
                                    : "NO_MATCH"
                                  : role === "doctor"
                                  ? "Pending"
                                  : item.status}
                              </span>
                            </div>
                            <p className="mt-1 text-xs text-[#475569]">
                              {role === "doctor"
                                ? sanitizeClinicalText(item.explanation)
                                : item.explanation}
                            </p>
                            {item.values.length > 0 && (
                              <div className="mt-2 flex flex-wrap gap-1.5">
                                {item.values.map((v, idx) => (
                                  <span
                                    key={idx}
                                    className="rounded border border-[#E2E8F0] bg-white px-2 py-0.5 font-mono text-[11px] text-[#1E293B]"
                                  >
                                    {v}
                                  </span>
                                ))}
                              </div>
                            )}
                            {role === "admin" && item.cypher && (
                              <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words rounded border border-[#E2E8F0] bg-white p-2 font-mono text-[10.5px] text-[#0369A1]">
                                {item.cypher}
                              </pre>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </section>
      )}

      {/* Inline Overlay PDF Viewer Modal */}
      <PdfViewerModal
        docId={pdfModal?.docId ?? null}
        docTitle={pdfModal?.docTitle}
        docMeta={pdfModal?.docMeta}
        onClose={() => setPdfModal(null)}
      />
    </div>
  );
}
