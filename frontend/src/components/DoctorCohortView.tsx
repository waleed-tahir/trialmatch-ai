import { useMemo, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  Search,
  Users,
  XCircle,
} from "lucide-react";
import type { PatientMatchResult, PhysicianDecision, PipelineResult } from "../types";
import {
  computeMatchConfidence,
  computeOverallCriteriaMetPct,
  derivePrimaryConditions,
  exportCohortCsv,
} from "../utils/clinical";
import { ConflictsPill, DecisionPill, OverallStatusBadge } from "./badges";

interface DoctorCohortViewProps {
  result: PipelineResult;
  decisions: Record<string, PhysicianDecision>;
  onSelectPatient: (patientId: string) => void;
}

const PAGE_SIZE = 8;

export function DoctorCohortView({
  result,
  decisions,
  onSelectPatient,
}: DoctorCohortViewProps) {
  const [filter, setFilter] = useState<"ALL" | "ELIGIBLE" | "NEEDS_REVIEW" | "EXCLUDED">("ALL");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  const counts = useMemo(() => {
    const patients = result.patients;
    const avgPct =
      patients.length > 0
        ? Math.round(
            patients.reduce((acc, p) => acc + computeOverallCriteriaMetPct(p).pct, 0) /
              patients.length
          )
        : 0;
    return {
      total: patients.length,
      eligible: patients.filter((p) => p.overall_eligibility === "ELIGIBLE").length,
      review: patients.filter(
        (p) =>
          p.overall_eligibility === "NEEDS_REVIEW" ||
          p.overall_eligibility === "INSUFFICIENT_DATA"
      ).length,
      excluded: patients.filter(
        (p) => p.overall_eligibility === "EXCLUDED" || p.overall_eligibility === "INELIGIBLE"
      ).length,
      avgPct,
    };
  }, [result.patients]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return result.patients.filter((p) => {
      if (filter === "ELIGIBLE" && p.overall_eligibility !== "ELIGIBLE") return false;
      if (
        filter === "NEEDS_REVIEW" &&
        p.overall_eligibility !== "NEEDS_REVIEW" &&
        p.overall_eligibility !== "INSUFFICIENT_DATA"
      )
        return false;
      if (
        filter === "EXCLUDED" &&
        p.overall_eligibility !== "EXCLUDED" &&
        p.overall_eligibility !== "INELIGIBLE"
      )
        return false;

      if (!q) return true;
      const cond = derivePrimaryConditions(p).toLowerCase();
      return (
        p.patient_id.toLowerCase().includes(q) ||
        p.patient_name.toLowerCase().includes(q) ||
        cond.includes(q)
      );
    });
  }, [result.patients, filter, query]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  return (
    <div className="space-y-5">
      {/* Clinical Pre-Screening → Notes Review Funnel Summary */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-2 text-[#475569]">
            <span className="rounded-md bg-[#E0F2FE] px-2 py-0.5 font-semibold text-[#0369A1]">
              Step 1 · Pre-Screened Shortlist
            </span>
            <span className="font-medium text-[#1E293B]">{counts.total} patients</span>
            <ArrowRight className="h-3.5 w-3.5 text-[#94A3B8]" />
            <span className="rounded-md bg-[#F5F3FF] px-2 py-0.5 font-semibold text-[#6D28D9]">
              Step 2 · Notes &amp; Reports Review
            </span>
            <span className="font-medium text-[#1E293B]">
              {result.trace.unstructured_count + result.trace.escalated_count} narrative statements
            </span>
            <ArrowRight className="h-3.5 w-3.5 text-[#94A3B8]" />
            <span className="rounded-md bg-[#DCFCE7] px-2 py-0.5 font-semibold text-[#15803D]">
              Avg Criteria Met: {counts.avgPct}%
            </span>
          </div>
          <span className="text-[#64748B]">{result.trial.nct_id}</span>
        </div>
      </section>

      {/* Clinical Summary KPI Cards */}
      <section className="grid grid-cols-2 gap-3.5 md:grid-cols-4">
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[#5C6B73]">
            <span>Shortlisted Cohort</span>
            <Users className="h-4 w-4 text-[#0088CA]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#1E293B]">{counts.total}</div>
          <div className="mt-1 text-[11px] text-[#64748B]">Passed initial pre-screening</div>
        </div>

        <div className="rounded-xl border border-[#7DD3FC] bg-[#F0F9FF] p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[#0369A1]">
            <span>Eligible</span>
            <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#15803D]">{counts.eligible}</div>
          <div className="mt-1 text-[11px] text-[#0369A1]/80">Inclusion met · No exclusions</div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[#5C6B73]">
            <span>Needs Review</span>
            <AlertTriangle className="h-4 w-4 text-[#D97706]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#B45309]">{counts.review}</div>
          <div className="mt-1 text-[11px] text-[#64748B]">Discrepancies or pending labs</div>
        </div>

        <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
          <div className="flex items-center justify-between text-xs font-medium text-[#5C6B73]">
            <span>Excluded</span>
            <XCircle className="h-4 w-4 text-[#DC2626]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#B91C1C]">{counts.excluded}</div>
          <div className="mt-1 text-[11px] text-[#64748B]">Triggered exclusion criteria</div>
        </div>
      </section>

      {/* Patient Cohort Table */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#E2E8F0] px-5 py-4">
          <div>
            <h3 className="text-[15px] font-semibold text-[#1E293B]">
              Shortlisted Patient Cohort ({result.patients.length} Patients)
            </h3>
            <p className="mt-0.5 text-xs text-[#5C6B73]">
              Overall percentage of inclusion and exclusion criteria satisfied per patient
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="inline-flex rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-0.5">
              {(
                [
                  { id: "ALL", label: `All (${counts.total})` },
                  { id: "ELIGIBLE", label: `Eligible (${counts.eligible})` },
                  { id: "NEEDS_REVIEW", label: `Needs Review (${counts.review})` },
                  { id: "EXCLUDED", label: `Excluded (${counts.excluded})` },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    setFilter(tab.id);
                    setPage(1);
                  }}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                    filter === tab.id
                      ? "bg-white text-[#1E293B] shadow-sm"
                      : "text-[#5C6B73] hover:text-[#1E293B]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => exportCohortCsv(filtered, result.trial.nct_id, false, decisions)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-xs font-medium text-[#333333] transition-colors hover:bg-[#F8FAFC]"
            >
              <Download className="h-3.5 w-3.5 text-[#5C6B73]" />
              Export CSV
            </button>

            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#64748B]" />
              <input
                type="text"
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setPage(1);
                }}
                placeholder="Search patient ID or condition..."
                className="w-56 rounded-lg border border-[#CBD5E1] bg-white py-1.5 pl-8 pr-3 text-xs text-[#333333] placeholder:text-[#94A3B8] focus:border-[#0088CA] focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-medium text-[#5C6B73]">
                <th className="px-5 py-3">Patient</th>
                <th className="px-4 py-3">Demographics</th>
                <th className="px-4 py-3">Primary Diagnosis</th>
                <th className="px-4 py-3">% Criteria Met</th>
                <th className="px-4 py-3">Inclusion / Exclusion</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Conflicts</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {pageItems.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-5 py-10 text-center text-sm text-[#5C6B73]">
                    No patients match your current filters.
                  </td>
                </tr>
              ) : (
                pageItems.map((p: PatientMatchResult) => {
                  const pctInfo = computeOverallCriteriaMetPct(p);
                  const conf = computeMatchConfidence(p);
                  const decision = decisions[p.patient_id];
                  const barColor =
                    pctInfo.pct >= 85
                      ? "bg-[#16A34A]"
                      : pctInfo.pct >= 60
                      ? "bg-[#D97706]"
                      : "bg-[#DC2626]";

                  return (
                    <tr
                      key={p.patient_id}
                      onClick={() => onSelectPatient(p.patient_id)}
                      className="cursor-pointer transition-colors hover:bg-[#F8FAFC]"
                    >
                      <td className="px-5 py-3.5">
                        <div className="font-medium text-[#1E293B]">{p.patient_id}</div>
                        <div className="text-[11px] text-[#64748B]">{p.patient_name}</div>
                      </td>
                      <td className="px-4 py-3.5 text-[#333333]">
                        {p.age} {p.gender.charAt(0).toUpperCase()}
                      </td>
                      <td className="px-4 py-3.5 text-[#333333]">
                        {derivePrimaryConditions(p)}
                      </td>
                      <td className="min-w-[150px] px-4 py-3.5">
                        <div className="flex items-center justify-between gap-2 text-xs">
                          <span className="font-bold text-[#1E293B]">{pctInfo.pct}%</span>
                          <span className="text-[10.5px] text-[#64748B]">
                            {pctInfo.met}/{pctInfo.total} · {conf}% conf
                          </span>
                        </div>
                        <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                          <div
                            className={`h-full rounded-full transition-all ${barColor}`}
                            style={{ width: `${pctInfo.pct}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-xs">
                        <div className="font-medium text-[#15803D]">
                          Inc: {p.inclusion_matched}/{p.inclusion_total} ({pctInfo.inclusionPct}%)
                        </div>
                        <div
                          className={`mt-0.5 font-medium ${
                            p.exclusions_triggered > 0 ? "text-[#B91C1C]" : "text-[#64748B]"
                          }`}
                        >
                          {p.exclusions_triggered > 0
                            ? `Excl: ${p.exclusions_triggered} triggered`
                            : `Excl: Clear (${pctInfo.exclusionsClear}/${p.exclusions_total})`}
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <OverallStatusBadge status={p.overall_eligibility} mode="doctor" />
                          {decision && <DecisionPill decision={decision} />}
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <ConflictsPill count={p.conflict_count} />
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectPatient(p.patient_id);
                          }}
                          className="rounded-md border border-[#CBD5E1] bg-white px-3 py-1 text-xs font-medium text-[#333333] transition-colors hover:border-[#0088CA] hover:text-[#0088CA]"
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Footer Pagination */}
        <div className="flex items-center justify-between border-t border-[#E2E8F0] px-5 py-3 text-xs text-[#5C6B73]">
          <span>
            Showing {filtered.length === 0 ? 0 : (safePage - 1) * PAGE_SIZE + 1}–
            {Math.min(safePage * PAGE_SIZE, filtered.length)} of {filtered.length} patients
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded px-2 py-1 text-[#5C6B73] hover:bg-[#F1F5F9] disabled:opacity-40"
            >
              &lt; Prev
            </button>
            {Array.from({ length: totalPages }, (_, i) => i + 1).map((n) => (
              <button
                key={n}
                type="button"
                onClick={() => setPage(n)}
                className={`h-7 min-w-[28px] rounded px-2 font-medium ${
                  n === safePage
                    ? "border border-[#CBD5E1] bg-[#F1F5F9] text-[#1E293B]"
                    : "text-[#5C6B73] hover:bg-[#F8FAFC]"
                }`}
              >
                {n}
              </button>
            ))}
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded px-2 py-1 text-[#5C6B73] hover:bg-[#F1F5F9] disabled:opacity-40"
            >
              Next &gt;
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
