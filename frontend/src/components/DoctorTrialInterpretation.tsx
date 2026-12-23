import { useMemo, useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ExternalLink,
  FileCheck2,
  FileText,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import type {
  ClassifiedCriterion,
  CriterionOverride,
  PipelineResult,
  RoutingTag,
} from "../types";
import {
  formatCategoryLabel,
  formatCriterionValue,
  sanitizeClinicalText,
} from "../utils/clinical";
import { DoctorMappingBadge } from "./badges";
import { applyCriterionOverride, CriterionEditorPanel } from "./CriterionEditorPanel";

interface DoctorTrialInterpretationProps {
  result: PipelineResult;
  criterionOverrides: Record<string, CriterionOverride>;
  onUpdateOverride: (criterionId: string, patch: Partial<CriterionOverride>) => void;
  onResetOverride: (criterionId: string) => void;
  onResetAllOverrides: () => void;
  onRerunWithChanges: () => void;
  loading: boolean;
  onOpenPatients: () => void;
}

export function DoctorTrialInterpretation({
  result,
  criterionOverrides,
  onUpdateOverride,
  onResetOverride,
  onResetAllOverrides,
  onRerunWithChanges,
  loading,
  onOpenPatients,
}: DoctorTrialInterpretationProps) {
  const [filter, setFilter] = useState<"INCLUSION" | "EXCLUSION">("INCLUSION");
  const [query, setQuery] = useState("");
  const [showRawProtocol, setShowRawProtocol] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(
    result.classified_criteria[0]?.criterion.criterion_id ?? null
  );

  const inclusionAll = useMemo(
    () => result.classified_criteria.filter((c) => c.criterion.type === "INCLUSION"),
    [result.classified_criteria]
  );
  const exclusionAll = useMemo(
    () => result.classified_criteria.filter((c) => c.criterion.type === "EXCLUSION"),
    [result.classified_criteria]
  );

  const overrideCount = Object.keys(criterionOverrides).length;

  const filterList = (list: ClassifiedCriterion[]) => {
    const q = query.trim().toLowerCase();
    if (!q) return list;
    return list.filter((cc) => {
      const ov = criterionOverrides[cc.criterion.criterion_id];
      const eff = applyCriterionOverride(cc.criterion, ov);
      return (
        cc.criterion.criterion_id.toLowerCase().includes(q) ||
        cc.criterion.raw_text.toLowerCase().includes(q) ||
        eff.entity.toLowerCase().includes(q) ||
        formatCategoryLabel(eff.category).toLowerCase().includes(q)
      );
    });
  };

  const inclusionFiltered = filter === "EXCLUSION" ? [] : filterList(inclusionAll);
  const exclusionFiltered = filter === "INCLUSION" ? [] : filterList(exclusionAll);

  const selected: ClassifiedCriterion | null =
    result.classified_criteria.find((c) => c.criterion.criterion_id === selectedId) ??
    inclusionFiltered[0] ??
    exclusionFiltered[0] ??
    result.classified_criteria[0] ??
    null;

  const renderSection = (
    title: string,
    subtitle: string,
    items: ClassifiedCriterion[],
    tone: "inclusion" | "exclusion"
  ) => {
    if (items.length === 0) return null;
    const isInc = tone === "inclusion";
    return (
      <div className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] px-5 py-3.5">
          <div className="flex items-center gap-2">
            {isInc ? (
              <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
            ) : (
              <ShieldAlert className="h-4 w-4 text-[#DC2626]" />
            )}
            <div>
              <h3 className="text-[14.5px] font-semibold text-[#1E293B]">
                {title} ({items.length})
              </h3>
              <p className="text-[11.5px] text-[#5C6B73]">{subtitle}</p>
            </div>
          </div>
          <span
            className={`rounded-md border px-2 py-0.5 text-[10.5px] font-semibold uppercase tracking-wide ${
              isInc
                ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                : "border-[#FECACA] bg-[#FEE2E2] text-[#B91C1C]"
            }`}
          >
            {isInc ? "Must Meet" : "Must Not Meet"}
          </span>
        </div>

        <div className="divide-y divide-[#F1F5F9]">
          {items.map((cc) => {
            const cid = cc.criterion.criterion_id;
            const ov = criterionOverrides[cid];
            const eff = applyCriterionOverride(cc.criterion, ov);
            const effectiveTag: RoutingTag = ov?.routing_tag ?? cc.routing_tag;
            const isModified = Boolean(ov && Object.keys(ov).length > 0);
            const active = selected?.criterion.criterion_id === cid;

            return (
              <div
                key={cid}
                onClick={() => setSelectedId(cid)}
                className={`flex cursor-pointer flex-col gap-2.5 px-5 py-3.5 transition-colors sm:flex-row sm:items-start sm:justify-between ${
                  active
                    ? "border-l-4 border-l-[#0088CA] bg-[#F0F9FF]/80"
                    : "hover:bg-[#F8FAFC]"
                }`}
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-[#1E293B]">{cid}</span>
                    <span className="rounded bg-[#F1F5F9] px-2 py-0.5 text-[10.5px] font-medium text-[#475569]">
                      {formatCategoryLabel(eff.category)}
                    </span>
                    <span className="rounded bg-[#EFF6FF] px-2 py-0.5 text-[10.5px] font-semibold text-[#1D4ED8]">
                      {eff.entity} · {formatCriterionValue(eff)}
                    </span>
                    {isModified && (
                      <span className="rounded border border-[#F59E0B]/60 bg-[#FEF3C7] px-1.5 py-0.5 text-[9.5px] font-semibold text-[#B45309]">
                        Modified
                      </span>
                    )}
                  </div>
                  <p className="mt-1.5 text-[12.5px] leading-snug text-[#475569]">
                    <span className="font-medium text-[#64748B]">Original: </span>
                    &ldquo;{cc.criterion.raw_text}&rdquo;
                  </p>
                  {cc.serialized_nlp && (
                    <p className="mt-1 text-[11.5px] leading-snug text-[#0369A1]">
                      <span className="font-semibold">Interpretation: </span>
                      {sanitizeClinicalText(cc.serialized_nlp)}
                    </p>
                  )}
                </div>

                <div
                  className="flex shrink-0 items-center gap-2"
                  onClick={(e) => e.stopPropagation()}
                >
                  <DoctorMappingBadge tag={effectiveTag} overridden={Boolean(ov?.routing_tag)} />
                  {isModified && (
                    <button
                      type="button"
                      title="Reset statement"
                      onClick={() => onResetOverride(cid)}
                      className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-[#CBD5E1] bg-white text-[#5C6B73] hover:border-[#0088CA] hover:text-[#0088CA]"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-5">
      {/* Protocol Summary Header */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md bg-[#E0F2FE] px-2.5 py-0.5 font-mono text-xs font-semibold text-[#0369A1]">
                {result.trial.nct_id}
              </span>
              <span className="text-xs text-[#5C6B73]">
                {result.trial.phase.join(", ") || "Clinical Trial"} · {result.trial.status} ·
                Sponsor: {result.trial.sponsor}
              </span>
            </div>
            <h2 className="mt-1.5 text-[17px] font-semibold text-[#1E293B]">
              {result.trial.title}
            </h2>
            <p className="mt-1 max-w-4xl text-[12.5px] leading-relaxed text-[#5C6B73]">
              Click any statement below to customize its category, disease/lab/medication code,
              numerical operator, target value, dosage unit, timeframe, or record source mapping.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {overrideCount > 0 && (
              <button
                type="button"
                onClick={onRerunWithChanges}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#0088CA] px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#006BA1] disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                Apply &amp; Re-Screen
              </button>
            )}
            <button
              type="button"
              onClick={onOpenPatients}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-[#0088CA] bg-[#F0F9FF] px-3.5 py-2 text-xs font-semibold text-[#006BA1] transition-colors hover:bg-[#E0F2FE]"
            >
              <FileCheck2 className="h-4 w-4" />
              View Shortlisted Patients
            </button>
          </div>
        </div>

        {/* Summary Counters */}
        <div className="mt-4 grid grid-cols-2 gap-3 border-t border-[#F1F5F9] pt-4 sm:grid-cols-4">
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wide text-[#64748B]">
              Total Statements
            </div>
            <div className="mt-0.5 text-xl font-bold text-[#1E293B]">
              {result.classified_criteria.length}
            </div>
          </div>
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wide text-[#64748B]">
              Inclusion Criteria
            </div>
            <div className="mt-0.5 text-xl font-bold text-[#15803D]">{inclusionAll.length}</div>
          </div>
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wide text-[#64748B]">
              Exclusion Criteria
            </div>
            <div className="mt-0.5 text-xl font-bold text-[#B91C1C]">{exclusionAll.length}</div>
          </div>
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wide text-[#64748B]">
              Modified Rules
            </div>
            <div className="mt-0.5 flex items-center gap-2 text-xl font-bold text-[#B45309]">
              {overrideCount}
              {overrideCount > 0 && (
                <button
                  type="button"
                  onClick={onResetAllOverrides}
                  className="rounded border border-[#CBD5E1] bg-white px-2 py-0.5 text-[11px] font-medium text-[#5C6B73] hover:bg-[#F8FAFC]"
                >
                  Reset All
                </button>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Layer 1: Original Imported Protocol Text from ClinicalTrials.gov */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5">
          <button
            type="button"
            onClick={() => setShowRawProtocol((s) => !s)}
            className="flex items-center gap-2 text-left"
          >
            {showRawProtocol ? (
              <ChevronDown className="h-4 w-4 text-[#64748B]" />
            ) : (
              <ChevronRight className="h-4 w-4 text-[#64748B]" />
            )}
            <FileText className="h-4 w-4 text-[#0088CA]" />
            <span className="text-[14px] font-semibold text-[#1E293B]">
              1. Original Protocol Statements ({result.trial.source || "ClinicalTrials.gov"})
            </span>
          </button>

          <a
            href={`https://clinicaltrials.gov/study/${encodeURIComponent(result.trial.nct_id)}#eligibility-criteria`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 rounded-md border border-[#CBD5E1] bg-white px-2.5 py-1 text-[11px] font-medium text-[#006BA1] transition-colors hover:border-[#0088CA] hover:bg-[#F0F9FF]"
          >
            View on ClinicalTrials.gov
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        {showRawProtocol && (
          <div className="border-t border-[#E2E8F0] bg-[#F8FAFC] px-5 py-4">
            <pre className="max-h-60 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-[#E2E8F0] bg-white p-4 font-sans text-[12.5px] leading-relaxed text-[#334155]">
              {result.trial.raw_eligibility_criteria ||
                "No raw eligibility protocol text provided."}
            </pre>
            <p className="mt-2 text-[11px] text-[#64748B]">
              Verbatim text imported directly from ClinicalTrials.gov before any automated
              interpretation or breakdown below.
            </p>
          </div>
        )}
      </section>

      {/* Filter & Search Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-lg border border-[#E2E8F0] bg-white p-0.5">
          {(
            [
              { id: "INCLUSION", label: `Inclusion (${inclusionAll.length})` },
              { id: "EXCLUSION", label: `Exclusion (${exclusionAll.length})` },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setFilter(tab.id)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                filter === tab.id
                  ? "bg-[#F0F9FF] text-[#006BA1]"
                  : "text-[#5C6B73] hover:text-[#1E293B]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#64748B]" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search statements, drugs, labs..."
            className="w-64 rounded-lg border border-[#CBD5E1] bg-white py-1.5 pl-8 pr-3 text-xs text-[#333333] placeholder:text-[#94A3B8] focus:border-[#0088CA] focus:outline-none"
          />
        </div>
      </div>

      {/* Main Split-Pane: Individual Statements Breakdown + Full Multi-Type Editor */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="min-w-0 space-y-5 lg:col-span-7">
          {renderSection(
            "Inclusion Criteria Statements",
            "Individual requirements a patient must meet to qualify for this trial",
            inclusionFiltered,
            "inclusion"
          )}
          {renderSection(
            "Exclusion Criteria Statements",
            "Individual conditions or factors that disqualify a patient from enrollment",
            exclusionFiltered,
            "exclusion"
          )}
          {inclusionFiltered.length === 0 && exclusionFiltered.length === 0 && (
            <div className="rounded-xl border border-[#E2E8F0] bg-white p-10 text-center text-sm text-[#5C6B73]">
              No protocol statements match your search.
            </div>
          )}
        </div>

        {/* Right: Statement Editor Panel */}
        <aside className="min-w-0 lg:col-span-5">
          <div className="sticky top-[132px] space-y-4 rounded-xl border border-[#E2E8F0] bg-white p-5">
            {!selected ? (
              <div className="py-12 text-center text-sm text-[#5C6B73]">
                Select any inclusion or exclusion statement to modify its entity, operator, value,
                unit, or source mapping.
              </div>
            ) : (
              <>
                <div className="border-b border-[#E2E8F0] pb-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-[15px] font-semibold text-[#1E293B]">
                      Statement Editor: {selected.criterion.criterion_id}
                    </h3>
                    <span
                      className={`rounded-md border px-2 py-0.5 text-[10.5px] font-semibold ${
                        selected.criterion.type === "INCLUSION"
                          ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                          : "border-[#FECACA] bg-[#FEE2E2] text-[#B91C1C]"
                      }`}
                    >
                      {selected.criterion.type === "INCLUSION" ? "Inclusion" : "Exclusion"}
                    </span>
                  </div>
                  <div className="mt-3 space-y-2.5">
                    {/* Layer 1: Original Statement */}
                    <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                      <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-wide text-[#475569]">
                        <FileText className="h-3 w-3 text-[#64748B]" />
                        1. Original Statement (ClinicalTrials.gov)
                      </div>
                      <p className="mt-1 text-[12.5px] leading-relaxed text-[#1E293B]">
                        &ldquo;{selected.criterion.raw_text}&rdquo;
                      </p>
                    </div>

                    {/* Layer 2: Interpretation */}
                    <div className="rounded-lg border border-[#BAE6FD] bg-[#F0F9FF] p-3">
                      <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-wide text-[#0369A1]">
                        <Sparkles className="h-3 w-3" />
                        2. Automated Interpretation
                      </div>
                      <p className="mt-1 text-[12.5px] leading-relaxed text-[#1E293B]">
                        {sanitizeClinicalText(
                          selected.serialized_nlp ||
                            `${selected.criterion.entity}: ${formatCriterionValue(selected.criterion)}`
                        )}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Layer 3: Editable Structured Breakdown */}
                <div>
                  <div className="mb-1.5 text-[10.5px] font-semibold uppercase tracking-wide text-[#475569]">
                    3. Structured Breakdown &amp; Editable Rules
                  </div>
                  <CriterionEditorPanel
                    classified={selected}
                    override={criterionOverrides[selected.criterion.criterion_id]}
                    mode="doctor"
                    onUpdate={onUpdateOverride}
                    onReset={onResetOverride}
                  />
                </div>
              </>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}
