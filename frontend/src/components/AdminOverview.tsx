import { useMemo, useState } from "react";
import { Download, Search } from "lucide-react";
import type { PatientMatchResult, PhysicianDecision, PipelineResult, RoutingTag } from "../types";
import {
  computeMatchConfidence,
  computeOverallCriteriaMetPct,
  derivePrimaryConditions,
  exportCohortCsv,
} from "../utils/clinical";
import { ConflictsPill, DecisionPill, OverallStatusBadge } from "./badges";

interface AdminOverviewProps {
  result: PipelineResult;
  decisions: Record<string, PhysicianDecision>;
  mappingOverrides: Record<string, RoutingTag>;
  forceFallback: boolean;
  onToggleForceFallback: (val: boolean) => void;
  onSelectPatient: (patientId: string) => void;
}

const PAGE_SIZE = 8;

export function AdminOverview({
  result,
  decisions,
  mappingOverrides,
  forceFallback,
  onToggleForceFallback,
  onSelectPatient,
}: AdminOverviewProps) {
  const [filter, setFilter] = useState<"ALL" | "ELIGIBLE" | "NEEDS_REVIEW" | "EXCLUDED">("ALL");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  const routingCounts = useMemo(() => {
    const out = { BASE_PRESCREEN: 0, STRUCTURED: 0, UNSTRUCTURED: 0 };
    for (const cc of result.classified_criteria) {
      const tag = mappingOverrides[cc.criterion.criterion_id] ?? cc.routing_tag;
      out[tag] += 1;
    }
    return out;
  }, [result.classified_criteria, mappingOverrides]);

  const counts = useMemo(() => {
    const patients = result.patients;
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
      {/* 6-Card Pipeline Transparency Bar (Screenshot 1) */}
      <section>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[16px] font-semibold text-[#1E293B]">
            Pipeline Transparency Bar
          </h2>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-[#E2E8F0] bg-white px-3 py-1 text-xs text-[#475569]">
            <input
              type="checkbox"
              checked={forceFallback}
              onChange={(e) => onToggleForceFallback(e.target.checked)}
              className="rounded border-[#CBD5E1] text-[#0088CA] focus:ring-[#0088CA]"
            />
            Force Fallback on Next Run
          </label>
        </div>

        <div className="grid grid-cols-2 gap-3 lg:grid-cols-6">
          {/* Card 1: Execution Path */}
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
            <div className="text-[12px] font-semibold text-[#334155]">Execution Path</div>
            <div className="mt-2">
              <span className="inline-flex items-center rounded-full border border-[#BAE6FD] bg-[#E0F2FE] px-2.5 py-0.5 text-[11px] font-semibold text-[#0369A1]">
                {result.trace.execution_path === "COMBINED_QUERY"
                  ? "Combined Cypher"
                  : "Fallback: Pre-Screen"}
              </span>
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#64748B]">
              {result.trace.execution_path === "COMBINED_QUERY"
                ? "Single compiled Neo4j query matched cohort"
                : "Combined Cypher query 0 matches → decomposed fallback"}
            </p>
          </div>

          {/* Card 2: Base Pre-Screen */}
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
            <div className="text-[12px] font-semibold text-[#334155]">Base Pre-Screen</div>
            <div className="mt-1.5 text-[28px] font-bold leading-tight text-[#1E293B]">
              {routingCounts.BASE_PRESCREEN}
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#64748B]">
              Demographics, disease, core meds
            </p>
          </div>

          {/* Card 3: Structured (Neo4j) */}
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
            <div className="text-[12px] font-semibold text-[#334155]">Structured (Neo4j)</div>
            <div className="mt-1.5 text-[28px] font-bold leading-tight text-[#1E293B]">
              {routingCounts.STRUCTURED}
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#64748B]">
              Schema-matched Cypher queries
            </p>
          </div>

          {/* Card 4: Unstructured (Milvus) */}
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
            <div className="text-[12px] font-semibold text-[#334155]">
              Unstructured (Milvus)
            </div>
            <div className="mt-1.5 text-[28px] font-bold leading-tight text-[#1E293B]">
              {routingCounts.UNSTRUCTURED}
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#64748B]">
              Clinical notes RAG evaluation
            </p>
          </div>

          {/* Card 5: Escalated */}
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-4">
            <div className="text-[12px] font-semibold text-[#334155]">Escalated</div>
            <div className="mt-1.5 text-[28px] font-bold leading-tight text-[#1E293B]">
              {result.trace.escalated_count}
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#64748B]">
              0-patient queries sent to LLM
            </p>
          </div>

          {/* Card 6: Shortlisted (Blue Highlight Border) */}
          <div className="rounded-xl border border-[#38BDF8] bg-[#F0F9FF] p-4">
            <div className="text-[12px] font-semibold text-[#0369A1]">Shortlisted</div>
            <div className="mt-1.5 text-[28px] font-bold leading-tight text-[#1E293B]">
              {result.patients.length}
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#0369A1]/85">
              Candidates matching base criteria
            </p>
          </div>
        </div>

        {result.trace.notes.length > 0 && (
          <div className="mt-3 rounded-lg border border-[#FCD34D] bg-[#FFFBEB] px-4 py-2 text-xs text-[#92400E]">
            {result.trace.notes.join(" · ")}
          </div>
        )}
      </section>

      {/* Shortlisted Patient Cohort Table (Screenshot 1) */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#E2E8F0] px-5 py-4">
          <div>
            <h3 className="text-[16px] font-semibold text-[#1E293B]">
              Shortlisted Patient Cohort ({result.patients.length} Patients)
            </h3>
            <p className="mt-0.5 text-xs text-[#5C6B73]">
              Candidates evaluated across Neo4j graph queries and Milvus unstructured RAG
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
              onClick={() => exportCohortCsv(filtered, result.trial.nct_id, true, decisions)}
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
                <th className="px-5 py-3">Patient ID</th>
                <th className="px-4 py-3">Demographics</th>
                <th className="px-4 py-3">Primary Diagnosis</th>
                <th className="px-4 py-3">Eligibility Status</th>
                <th className="px-4 py-3">% Criteria Met</th>
                <th className="px-4 py-3">Inc / Excl</th>
                <th className="px-4 py-3">Conflicts</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {pageItems.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-5 py-10 text-center text-sm text-[#5C6B73]">
                    No patients match your current filters.
                  </td>
                </tr>
              ) : (
                pageItems.map((p: PatientMatchResult) => {
                  const conf = computeMatchConfidence(p);
                  const pctInfo = computeOverallCriteriaMetPct(p);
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
                      <td className="px-5 py-3.5 font-mono text-[12.5px] font-medium text-[#1E293B]">
                        {p.patient_id}
                      </td>
                      <td className="px-4 py-3.5 text-[#333333]">
                        {p.age} {p.gender.charAt(0).toUpperCase()}
                      </td>
                      <td className="px-4 py-3.5 text-[#333333]">
                        {derivePrimaryConditions(p)}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <OverallStatusBadge status={p.overall_eligibility} mode="admin" />
                          {decision && <DecisionPill decision={decision} />}
                        </div>
                      </td>
                      <td className="min-w-[140px] px-4 py-3.5">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-bold text-[#1E293B]">{pctInfo.pct}%</span>
                          <span className="text-[10.5px] text-[#64748B]">
                            {pctInfo.met}/{pctInfo.total}
                          </span>
                        </div>
                        <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                          <div
                            className={`h-full rounded-full ${barColor}`}
                            style={{ width: `${pctInfo.pct}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3.5 font-mono text-xs text-[#5C6B73]">
                        {p.inclusion_matched}/{p.inclusion_total} · {p.exclusions_triggered}ex
                      </td>
                      <td className="px-4 py-3.5">
                        <ConflictsPill count={p.conflict_count} />
                      </td>
                      <td className="px-4 py-3.5 font-medium text-[#1E293B]">{conf}%</td>
                      <td className="px-5 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectPatient(p.patient_id);
                          }}
                          className="rounded-md border border-[#CBD5E1] bg-white px-3 py-1 text-xs font-medium text-[#333333] transition-colors hover:border-[#0088CA] hover:text-[#0088CA]"
                        >
                          Inspect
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
