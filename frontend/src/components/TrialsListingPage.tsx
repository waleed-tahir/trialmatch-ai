import { useMemo, useState } from "react";
import {
  ArrowRight,
  Building2,
  FileSearch,
  FlaskConical,
  Loader2,
  Play,
  Plus,
  Search,
} from "lucide-react";
import type { TrialMetadata, UserRole } from "../types";

interface TrialsListingPageProps {
  role: UserRole;
  trials: TrialMetadata[];
  activeNctId: string | null;
  loadingMatch: boolean;
  onAddCustomTrial: (nctId: string) => Promise<void>;
  onOpenInterpretation: (nctId: string) => void;
  onRunScreening: (nctId: string) => void;
}

export function TrialsListingPage({
  role,
  trials,
  activeNctId,
  loadingMatch,
  onAddCustomTrial,
  onOpenInterpretation,
  onRunScreening,
}: TrialsListingPageProps) {
  const [query, setQuery] = useState("");
  const [phaseFilter, setPhaseFilter] = useState<string>("ALL");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [customNct, setCustomNct] = useState("");
  const [fetchingCustom, setFetchingCustom] = useState(false);

  const phases = useMemo(() => {
    const set = new Set<string>();
    trials.forEach((t) => t.phase.forEach((p) => set.add(p)));
    return Array.from(set).sort();
  }, [trials]);

  const statuses = useMemo(() => {
    const set = new Set<string>();
    trials.forEach((t) => {
      if (t.status) set.add(t.status);
    });
    return Array.from(set).sort();
  }, [trials]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return trials.filter((t) => {
      if (phaseFilter !== "ALL" && !t.phase.includes(phaseFilter)) return false;
      if (statusFilter !== "ALL" && t.status !== statusFilter) return false;
      if (!q) return true;
      return (
        t.nct_id.toLowerCase().includes(q) ||
        t.title.toLowerCase().includes(q) ||
        t.sponsor.toLowerCase().includes(q) ||
        t.conditions.some((c) => c.toLowerCase().includes(q)) ||
        t.brief_summary.toLowerCase().includes(q)
      );
    });
  }, [trials, query, phaseFilter, statusFilter]);

  async function handleFetchCustom(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = customNct.trim().toUpperCase();
    if (!cleaned) return;
    setFetchingCustom(true);
    try {
      await onAddCustomTrial(cleaned);
      setCustomNct("");
    } finally {
      setFetchingCustom(false);
    }
  }

  return (
    <div className="space-y-5">
      {/* Intro & Workflow Step Strip */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <h1 className="text-[19px] font-bold tracking-tight text-[#1E293B]">
              Clinical Trials Directory
            </h1>
            <p className="mt-1 text-[13px] text-[#5C6B73]">
              {role === "doctor"
                ? "Select a clinical protocol to inspect and customize individual eligibility statements, screen shortlisted patients, and review complete patient records."
                : "Select a demo protocol or fetch a live NCT ID from ClinicalTrials.gov to inspect criteria parsing, routing rules, Cypher/RAG execution, and patient reconciliation."}
            </p>
          </div>

          {/* Fetch Custom NCT ID */}
          <form onSubmit={handleFetchCustom} className="flex w-full items-center gap-2 sm:w-auto">
            <input
              type="text"
              value={customNct}
              onChange={(e) => setCustomNct(e.target.value)}
              placeholder="Fetch NCT ID (e.g. NCT04280705)"
              className="w-full rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-xs text-[#1E293B] placeholder:text-[#94A3B8] focus:border-[#0088CA] focus:outline-none sm:w-56"
            />
            <button
              type="submit"
              disabled={fetchingCustom || !customNct.trim()}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3.5 py-2 text-xs font-semibold text-[#1E293B] transition-colors hover:border-[#0088CA] hover:text-[#0088CA] disabled:opacity-50"
            >
              {fetchingCustom ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Plus className="h-3.5 w-3.5" />
              )}
              Load Trial
            </button>
          </form>
        </div>
      </section>

      {/* Filters & Search */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#64748B]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search NCT ID, disease, title, or sponsor..."
              className="w-72 rounded-lg border border-[#CBD5E1] bg-white py-1.5 pl-8 pr-3 text-xs text-[#333333] placeholder:text-[#94A3B8] focus:border-[#0088CA] focus:outline-none"
            />
          </div>

          <select
            aria-label="Filter by phase"
            value={phaseFilter}
            onChange={(e) => setPhaseFilter(e.target.value)}
            className="rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#333333] focus:border-[#0088CA] focus:outline-none"
          >
            <option value="ALL">All Phases</option>
            {phases.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#333333] focus:border-[#0088CA] focus:outline-none"
          >
            <option value="ALL">All Statuses</option>
            {statuses.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>

        <span className="text-xs text-[#5C6B73]">
          Showing <strong className="text-[#1E293B]">{filtered.length}</strong> of {trials.length}{" "}
          trial{trials.length === 1 ? "" : "s"}
        </span>
      </div>

      {/* Trials Cards Grid */}
      {filtered.length === 0 ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-12 text-center">
          <FlaskConical className="mx-auto h-8 w-8 text-[#94A3B8]" />
          <p className="mt-3 text-sm font-medium text-[#1E293B]">No trials match your filters</p>
          <p className="mt-1 text-xs text-[#5C6B73]">
            Adjust your search or load a trial by NCT ID above.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-3">
          {filtered.map((t) => {
            const isActive = activeNctId?.toUpperCase() === t.nct_id.toUpperCase();
            const rawLines = t.raw_eligibility_criteria
              .split(/\n+/)
              .map((l) => l.trim())
              .filter(
                (l) =>
                  l.startsWith("-") ||
                  l.startsWith("*") ||
                  l.startsWith("•") ||
                  /^\d+\./.test(l)
              );
            const estCount = rawLines.length > 0 ? rawLines.length : null;

            return (
              <article
                key={t.nct_id}
                className={`flex flex-col rounded-xl border bg-white p-5 transition-all ${
                  isActive
                    ? "border-[#0088CA] ring-2 ring-[#0088CA]/15"
                    : "border-[#E2E8F0] hover:border-[#94A3B8]"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded-md bg-[#E0F2FE] px-2 py-0.5 font-mono text-xs font-semibold text-[#0369A1]">
                      {t.nct_id}
                    </span>
                    {isActive && (
                      <span className="rounded bg-[#DCFCE7] px-1.5 py-0.5 text-[10px] font-semibold text-[#15803D]">
                        Active
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-1.5">
                    {t.phase.length > 0 && (
                      <span className="rounded border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 text-[10.5px] font-medium text-[#475569]">
                        {t.phase.join(", ")}
                      </span>
                    )}
                    <span className="rounded border border-[#BBF7D0] bg-[#F0FDF4] px-2 py-0.5 text-[10.5px] font-semibold text-[#15803D]">
                      {t.status}
                    </span>
                  </div>
                </div>

                <h2 className="mt-3 text-[15px] font-semibold leading-snug text-[#1E293B]">
                  {t.title}
                </h2>

                {t.conditions.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {t.conditions.map((c) => (
                      <span
                        key={c}
                        className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-0.5 text-[11px] font-medium text-[#334155]"
                      >
                        {c}
                      </span>
                    ))}
                  </div>
                )}

                {t.brief_summary && (
                  <p className="mt-3 line-clamp-3 text-[12.5px] leading-relaxed text-[#5C6B73]">
                    {t.brief_summary}
                  </p>
                )}

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#F1F5F9] pt-3 text-[11.5px] text-[#64748B]">
                  <span className="inline-flex items-center gap-1 truncate">
                    <Building2 className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{t.sponsor || "Clinical Sponsor"}</span>
                  </span>
                  {estCount !== null && (
                    <span className="shrink-0 font-medium text-[#475569]">
                      ~{estCount} criteria statements
                    </span>
                  )}
                </div>

                <div className="mt-4 grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => onOpenInterpretation(t.nct_id)}
                    className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#CBD5E1] bg-white px-3 py-2 text-xs font-semibold text-[#1E293B] transition-colors hover:border-[#0088CA] hover:text-[#0088CA]"
                  >
                    <FileSearch className="h-3.5 w-3.5" />
                    Interpret
                  </button>
                  <button
                    type="button"
                    disabled={loadingMatch}
                    onClick={() => onRunScreening(t.nct_id)}
                    className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#0088CA] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#006BA1] disabled:opacity-60"
                  >
                    {loadingMatch && isActive ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Play className="h-3.5 w-3.5" />
                    )}
                    Screen Cohort
                    <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
