import { useMemo, useState } from "react";
import { ChevronDown, ChevronRight, ExternalLink, FileText, RefreshCw, Search, Sparkles } from "lucide-react";
import type {
  ClassifiedCriterion,
  CriterionOverride,
  PipelineResult,
  RoutingTag,
} from "../types";
import { RoutingTagBadge } from "./badges";
import { applyCriterionOverride, CriterionEditorPanel } from "./CriterionEditorPanel";

interface AdminCriteriaRoutingProps {
  result: PipelineResult;
  criterionOverrides: Record<string, CriterionOverride>;
  onUpdateOverride: (criterionId: string, patch: Partial<CriterionOverride>) => void;
  onResetOverride: (criterionId: string) => void;
  onRerunWithChanges: () => void;
  loading: boolean;
}

const PAGE_SIZE = 10;

export function AdminCriteriaRouting({
  result,
  criterionOverrides,
  onUpdateOverride,
  onResetOverride,
  onRerunWithChanges,
  loading,
}: AdminCriteriaRoutingProps) {
  const [typeFilter, setTypeFilter] = useState<"ALL" | "INCLUSION" | "EXCLUSION">("ALL");
  const [query, setQuery] = useState("");
  const [showRawProtocol, setShowRawProtocol] = useState(false);
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(
    result.classified_criteria[0]?.criterion.criterion_id ?? null
  );

  const counts = useMemo(() => {
    const all = result.classified_criteria;
    return {
      total: all.length,
      inclusion: all.filter((c) => c.criterion.type === "INCLUSION").length,
      exclusion: all.filter((c) => c.criterion.type === "EXCLUSION").length,
    };
  }, [result.classified_criteria]);

  const overrideCount = Object.keys(criterionOverrides).length;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return result.classified_criteria.filter((cc) => {
      if (typeFilter !== "ALL" && cc.criterion.type !== typeFilter) return false;
      if (!q) return true;
      const ov = criterionOverrides[cc.criterion.criterion_id];
      const eff = applyCriterionOverride(cc.criterion, ov);
      const tag = ov?.routing_tag ?? cc.routing_tag;
      return (
        cc.criterion.criterion_id.toLowerCase().includes(q) ||
        cc.criterion.raw_text.toLowerCase().includes(q) ||
        eff.entity.toLowerCase().includes(q) ||
        eff.category.toLowerCase().includes(q) ||
        tag.toLowerCase().includes(q)
      );
    });
  }, [result.classified_criteria, typeFilter, query, criterionOverrides]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageItems = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const selected: ClassifiedCriterion | null =
    result.classified_criteria.find((c) => c.criterion.criterion_id === selectedId) ??
    filtered[0] ??
    null;

  const selectedOverride = selected ? criterionOverrides[selected.criterion.criterion_id] : undefined;
  const selectedEffectiveCriterion = selected
    ? applyCriterionOverride(selected.criterion, selectedOverride)
    : null;
  const selectedEffectiveTag: RoutingTag = selected
    ? selectedOverride?.routing_tag ?? selected.routing_tag
    : "UNSTRUCTURED";

  return (
    <div className="space-y-5">
      {/* Original Verbatim Protocol Text from ClinicalTrials.gov */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-3">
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
            <span className="text-[13.5px] font-semibold text-[#1E293B]">
              1. Original Protocol Text ({result.trial.source || "ClinicalTrials.gov"} · {result.trial.nct_id})
            </span>
          </button>
          <a
            href={`https://clinicaltrials.gov/study/${encodeURIComponent(result.trial.nct_id)}#eligibility-criteria`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 rounded-md border border-[#CBD5E1] bg-white px-2.5 py-1 text-[11px] font-medium text-[#006BA1] hover:border-[#0088CA] hover:bg-[#F0F9FF]"
          >
            ClinicalTrials.gov
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>
        {showRawProtocol && (
          <div className="border-t border-[#E2E8F0] bg-[#F8FAFC] px-5 py-4">
            <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-[#E2E8F0] bg-white p-4 font-mono text-[11.5px] leading-relaxed text-[#334155]">
              {result.trial.raw_eligibility_criteria || "No raw protocol text provided."}
            </pre>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      {/* Left: Parsed Eligibility Criteria Table */}
      <section className="flex min-w-0 flex-col rounded-xl border border-[#E2E8F0] bg-white lg:col-span-7">
        <div className="border-b border-[#E2E8F0] px-5 py-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-[16px] font-semibold text-[#1E293B]">
                Parsed Eligibility Criteria ({counts.total} Total)
              </h2>
              <p className="mt-0.5 text-xs text-[#5C6B73]">
                Extracted from {result.trial.source} · Click any row to modify entity codes,
                operators, values, or routing
              </p>
            </div>
            {overrideCount > 0 && (
              <button
                type="button"
                onClick={onRerunWithChanges}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#0088CA] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#006BA1] disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                Apply {overrideCount} Edit{overrideCount === 1 ? "" : "s"}
              </button>
            )}
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-0.5">
              {(
                [
                  { id: "ALL", label: `All (${counts.total})` },
                  { id: "INCLUSION", label: `Inclusion (${counts.inclusion})` },
                  { id: "EXCLUSION", label: `Exclusion (${counts.exclusion})` },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    setTypeFilter(tab.id);
                    setPage(1);
                  }}
                  className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
                    typeFilter === tab.id
                      ? "bg-white text-[#1E293B] shadow-sm"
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
                onChange={(e) => {
                  setQuery(e.target.value);
                  setPage(1);
                }}
                placeholder="Search criteria..."
                className="w-52 rounded-lg border border-[#CBD5E1] bg-white py-1.5 pl-8 pr-3 text-xs text-[#333333] placeholder:text-[#94A3B8] focus:border-[#0088CA] focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-xs font-medium text-[#5C6B73]">
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Criterion / Entity</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Routing Tag</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {pageItems.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-10 text-center text-sm text-[#5C6B73]">
                    No criteria match your filters.
                  </td>
                </tr>
              ) : (
                pageItems.map((cc) => {
                  const cid = cc.criterion.criterion_id;
                  const ov = criterionOverrides[cid];
                  const eff = applyCriterionOverride(cc.criterion, ov);
                  const active = selected?.criterion.criterion_id === cid;
                  const isMod = Boolean(ov && Object.keys(ov).length > 0);
                  return (
                    <tr
                      key={cid}
                      onClick={() => setSelectedId(cid)}
                      className={`cursor-pointer transition-colors ${
                        active
                          ? "border-l-4 border-l-[#0088CA] bg-[#F0F9FF]"
                          : "hover:bg-[#F8FAFC]"
                      }`}
                    >
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-semibold text-[#1E293B]">
                        {cid}
                        {isMod && (
                          <span className="ml-1.5 inline-block h-2 w-2 rounded-full bg-[#D97706]" title="Modified" />
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="font-medium text-[#1E293B]">{eff.entity}</div>
                        <div className="mt-0.5 line-clamp-2 text-[11.5px] text-[#5C6B73]">
                          {cc.criterion.raw_text}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-[11px] font-medium uppercase tracking-wide text-[#475569]">
                        {eff.category}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5">
                        <RoutingTagBadge
                          tag={ov?.routing_tag ?? cc.routing_tag}
                          escalated={cc.escalated}
                          overridden={Boolean(ov?.routing_tag)}
                        />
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
            {Math.min(safePage * PAGE_SIZE, filtered.length)} of {filtered.length} criteria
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

      {/* Right: Criterion Inspector & Full Editor */}
      <section className="min-w-0 rounded-xl border border-[#E2E8F0] bg-white p-5 lg:col-span-5">
        {!selected || !selectedEffectiveCriterion ? (
          <div className="py-16 text-center text-sm text-[#5C6B73]">
            Select a criterion row to edit its JSON fields, routing tag, Cypher, and NLP fallback.
          </div>
        ) : (
          <div className="min-w-0 space-y-4">
            <div className="border-b border-[#E2E8F0] pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-[16px] font-semibold text-[#1E293B]">
                  Criterion Inspector: {selected.criterion.criterion_id}
                </h3>
                <RoutingTagBadge
                  tag={selectedEffectiveTag}
                  escalated={selected.escalated}
                  overridden={Boolean(selectedOverride?.routing_tag)}
                />
              </div>
              <p className="mt-0.5 text-[11px] font-medium uppercase tracking-wide text-[#5C6B73]">
                {selected.criterion.criterion_id} · {selected.criterion.type} ·{" "}
                {selectedEffectiveCriterion.category}
              </p>
            </div>

            {/* Interactive 3-Layer Transparency: Original -> LLM Interpretation -> Structured Breakdown */}
            <div className="space-y-2.5">
              <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-wide text-[#475569]">
                  <FileText className="h-3 w-3 text-[#64748B]" />
                  1. Original Statement (ClinicalTrials.gov)
                </div>
                <p className="mt-1 break-words text-[12px] leading-relaxed text-[#1E293B]">
                  &ldquo;{selected.criterion.raw_text}&rdquo;
                </p>
              </div>
              <div className="rounded-lg border border-[#BAE6FD] bg-[#F0F9FF] p-3">
                <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-wide text-[#0369A1]">
                  <Sparkles className="h-3 w-3" />
                  2. LLM Interpretation
                </div>
                <p className="mt-1 break-words text-[12px] leading-relaxed text-[#1E293B]">
                  {selected.serialized_nlp || selected.routing_reason}
                </p>
              </div>
            </div>

            <div className="text-[10.5px] font-semibold uppercase tracking-wide text-[#475569]">
              3. Structured Breakdown &amp; Editable Rules
            </div>

            {/* Interactive Multi-Type Editor */}
            <CriterionEditorPanel
              classified={selected}
              override={selectedOverride}
              mode="admin"
              onUpdate={onUpdateOverride}
              onReset={onResetOverride}
            />

            {/* 1. Fixed Intermediate JSON (reflects live edits) */}
            <div className="min-w-0">
              <div className="text-[13px] font-semibold text-[#1E293B]">
                Effective Intermediate JSON
              </div>
              <pre className="mt-1.5 max-h-56 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 font-mono text-[11.5px] leading-relaxed text-[#1E293B]">
                {JSON.stringify(selectedEffectiveCriterion, null, 2)}
              </pre>
            </div>

            {/* 2. Rule-Based Schema Router */}
            <div className="min-w-0 border-t border-[#F1F5F9] pt-3">
              <div className="text-[13px] font-semibold text-[#1E293B]">
                Rule-Based Schema Router
              </div>
              <div className="mt-1.5 break-words text-xs text-[#333333]">
                <span className="font-medium text-[#5C6B73]">Matched Neo4j Schema: </span>
                <code className="break-all rounded bg-[#F1F5F9] px-1.5 py-0.5 font-mono text-[11px] text-[#0369A1]">
                  {selected.schema_target || "No graph match → UNSTRUCTURED"}
                </code>
              </div>
              <p className="mt-1.5 break-words text-[12px] leading-relaxed text-[#5C6B73]">
                {selected.routing_reason}
              </p>
              {selected.escalated && selected.escalation_reason && (
                <div className="mt-2 break-words rounded-lg border border-[#FCD34D] bg-[#FFFBEB] p-2.5 text-[11.5px] text-[#92400E]">
                  <strong>Escalation Reason:</strong> {selected.escalation_reason}
                </div>
              )}
            </div>

            {/* 3. Compiled Neo4j Cypher & Programmatic NLP Fallback */}
            <div className="min-w-0 border-t border-[#F1F5F9] pt-3">
              <div className="text-[13px] font-semibold text-[#1E293B]">
                Compiled Neo4j Cypher &amp; Params
              </div>

              {selected.generated_cypher ? (
                <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 font-mono text-[11.5px] leading-relaxed text-[#1E293B]">
                  {selected.generated_cypher}
                </pre>
              ) : (
                <div className="mt-2 rounded-lg border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-3 text-xs italic text-[#64748B]">
                  No Cypher compiled — routed directly to Milvus unstructured RAG.
                </div>
              )}

              {Object.keys(selected.cypher_params || {}).length > 0 && (
                <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-all rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 font-mono text-[11px] leading-relaxed text-[#475569]">
                  {`params:\n${JSON.stringify(selected.cypher_params, null, 2)}`}
                </pre>
              )}

              <div className="mt-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                <div className="text-[11px] font-semibold text-[#475569]">
                  Programmatic NLP Statement
                </div>
                <p className="mt-1 break-words text-[12.5px] leading-relaxed text-[#1E293B]">
                  {selected.serialized_nlp || selected.criterion.raw_text}
                </p>
              </div>
            </div>
          </div>
        )}
      </section>
      </div>
    </div>
  );
}
