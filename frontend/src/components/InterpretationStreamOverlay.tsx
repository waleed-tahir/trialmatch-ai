import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  Loader2,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import type { CriterionType, RoutingTag, UserRole } from "../types";
import { sanitizeClinicalText } from "../utils/clinical";
import { DoctorMappingBadge, RoutingTagBadge } from "./badges";
import { IS_GITHUB_PAGES, apiRunMatch } from "../utils/demoApi";

interface StageEvent {
  step: "fetch" | "parse" | "classify" | string;
  message: string;
  nct_id?: string;
  title?: string;
  total?: number;
}

interface CriterionEvent {
  index: number;
  total: number;
  criterion_id: string;
  type: CriterionType;
  category: string;
  entity: string;
  routing_tag: RoutingTag;
  raw_text: string;
}

interface CompleteEvent {
  total: number;
  inclusion_count: number;
  exclusion_count: number;
  base_prescreen: number;
  structured: number;
  unstructured: number;
}

interface InterpretationStreamOverlayProps {
  nctId: string | null;
  role: UserRole;
  matchReady: boolean;
  onFinished: () => void;
  onCancel: () => void;
}

export function InterpretationStreamOverlay({
  nctId,
  role,
  matchReady,
  onFinished,
  onCancel,
}: InterpretationStreamOverlayProps) {
  const [stage, setStage] = useState<StageEvent>({
    step: "fetch",
    message: "Loading clinical protocol...",
  });
  const [title, setTitle] = useState<string>("");
  const [total, setTotal] = useState<number>(0);
  const [items, setItems] = useState<CriterionEvent[]>([]);
  const [summary, setSummary] = useState<CompleteEvent | null>(null);
  const [streamDone, setStreamDone] = useState(false);
  const [streamError, setStreamError] = useState<string | null>(null);

  const feedEndRef = useRef<HTMLDivElement>(null);
  const finishedOnceRef = useRef(false);

  // Reset and subscribe to SSE stream whenever nctId changes
  useEffect(() => {
    if (!nctId) return;
    finishedOnceRef.current = false;
    setStage({ step: "fetch", message: "Loading clinical protocol..." });
    setTitle("");
    setTotal(0);
    setItems([]);
    setSummary(null);
    setStreamDone(false);
    setStreamError(null);

    if (IS_GITHUB_PAGES) {
      let cancelled = false;
      const timers: number[] = [];
      apiRunMatch(nctId, true, false)
        .then((res) => {
          if (cancelled) return;
          const all = res.classified_criteria;
          setTitle(res.trial.title);
          setTotal(all.length);
          setStage({
            step: "classify",
            message: `Classifying ${all.length} extracted statements from cached snapshot...`,
            total: all.length,
          });
          const stepMs = all.length > 20 ? 22 : 55;
          all.forEach((cc, i) => {
            const t = window.setTimeout(() => {
              if (cancelled) return;
              setItems((prev) => {
                if (prev.some((p) => p.criterion_id === cc.criterion.criterion_id)) return prev;
                return [
                  ...prev,
                  {
                    index: i + 1,
                    total: all.length,
                    criterion_id: cc.criterion.criterion_id,
                    type: cc.criterion.type,
                    category: cc.criterion.category,
                    entity: cc.criterion.entity,
                    routing_tag: cc.routing_tag,
                    raw_text: cc.criterion.raw_text,
                  },
                ];
              });
            }, i * stepMs);
            timers.push(t);
          });
          const endTimer = window.setTimeout(() => {
            if (cancelled) return;
            setSummary({
              total: all.length,
              inclusion_count: all.filter((c) => c.criterion.type === "INCLUSION").length,
              exclusion_count: all.filter((c) => c.criterion.type === "EXCLUSION").length,
              base_prescreen: all.filter((c) => c.routing_tag === "BASE_PRESCREEN").length,
              structured: all.filter((c) => c.routing_tag === "STRUCTURED").length,
              unstructured: all.filter((c) => c.routing_tag === "UNSTRUCTURED").length,
            });
            setStreamDone(true);
          }, all.length * stepMs + 80);
          timers.push(endTimer);
        })
        .catch(() => {
          if (!cancelled) setStreamDone(true);
        });
      return () => {
        cancelled = true;
        timers.forEach((t) => window.clearTimeout(t));
      };
    }

    const url = `/api/trials/${encodeURIComponent(nctId)}/interpret/stream?prefer_mock=true`;
    const es = new EventSource(url);

    es.addEventListener("stage", (ev) => {
      try {
        const data: StageEvent = JSON.parse((ev as MessageEvent).data);
        setStage(data);
        if (data.title) setTitle(data.title);
        if (typeof data.total === "number" && data.total > 0) setTotal(data.total);
      } catch {
        // Ignore malformed event chunk
      }
    });

    es.addEventListener("criterion", (ev) => {
      try {
        const data: CriterionEvent = JSON.parse((ev as MessageEvent).data);
        if (typeof data.total === "number" && data.total > 0) setTotal(data.total);
        setItems((prev) => {
          if (prev.some((p) => p.criterion_id === data.criterion_id)) return prev;
          return [...prev, data];
        });
      } catch {
        // Ignore malformed event chunk
      }
    });

    es.addEventListener("complete", (ev) => {
      try {
        const data: CompleteEvent = JSON.parse((ev as MessageEvent).data);
        setSummary(data);
        if (data.total > 0) setTotal(data.total);
      } catch {
        // Ignore
      }
      setStreamDone(true);
      es.close();
    });

    es.onerror = () => {
      // Allow graceful completion once /api/match finishes
      setStreamError("Live preview stream interrupted — finalizing protocol breakdown...");
      setStreamDone(true);
      es.close();
    };

    return () => {
      es.close();
    };
  }, [nctId]);

  // Auto-scroll statement feed as items stream in
  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [items.length]);

  // Dismiss cleanly 350ms after both stream & /api/match finish
  useEffect(() => {
    if (!nctId || !streamDone || !matchReady || finishedOnceRef.current) return;
    finishedOnceRef.current = true;
    const t = window.setTimeout(() => {
      onFinished();
    }, 350);
    return () => window.clearTimeout(t);
  }, [nctId, streamDone, matchReady, onFinished]);

  if (!nctId) return null;

  const isAllDone = streamDone && matchReady;
  const incCount =
    summary?.inclusion_count ?? items.filter((i) => i.type === "INCLUSION").length;
  const excCount =
    summary?.exclusion_count ?? items.filter((i) => i.type === "EXCLUSION").length;
  const baseCount =
    summary?.base_prescreen ?? items.filter((i) => i.routing_tag === "BASE_PRESCREEN").length;
  const structCount =
    summary?.structured ?? items.filter((i) => i.routing_tag === "STRUCTURED").length;
  const unstructCount =
    summary?.unstructured ?? items.filter((i) => i.routing_tag === "UNSTRUCTURED").length;

  const progressPct = isAllDone
    ? 100
    : streamDone
    ? 95
    : total > 0
    ? Math.min(92, Math.round((items.length / total) * 100))
    : stage.step === "fetch"
    ? 12
    : stage.step === "parse"
    ? 28
    : 45;

  const stepLabel =
    isAllDone
      ? "100% Complete"
      : streamDone
      ? "Finalizing results..."
      : stage.step === "fetch"
      ? "Step 1 · Fetching Protocol"
      : stage.step === "parse"
      ? "Step 2 · Interpreting Statements"
      : "Step 3 · Classifying Sources";

  const statusText = isAllDone
    ? "Protocol interpretation complete. Opening view..."
    : streamDone
    ? "Finishing patient eligibility alignment..."
    : role === "doctor"
    ? sanitizeClinicalText(stage.message)
    : stage.message;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-label={`Interpreting trial ${nctId}`}
    >
      <div className="flex max-h-[88vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border border-[#E2E8F0] bg-white shadow-xl">
        {/* Header */}
        <div className="border-b border-[#E2E8F0] bg-[#FFFFFF] px-5 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-[#E0F2FE] px-2 py-0.5 font-mono text-xs font-semibold text-[#0369A1]">
                  {nctId}
                </span>
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                    isAllDone
                      ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                      : "border-[#BAE6FD] bg-[#F0F9FF] text-[#0369A1]"
                  }`}
                >
                  {isAllDone ? (
                    <CheckCircle2 className="h-3 w-3" />
                  ) : (
                    <Loader2 className="h-3 w-3 animate-spin" />
                  )}
                  {stepLabel}
                </span>
              </div>
              {title && (
                <h3 className="mt-1.5 truncate text-[15px] font-semibold text-[#1E293B]">
                  {title}
                </h3>
              )}
              <p className="mt-0.5 text-xs text-[#5C6B73]">{statusText}</p>
            </div>

            <button
              type="button"
              onClick={onCancel}
              aria-label="Cancel interpretation"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#CBD5E1] bg-white text-[#64748B] transition-colors hover:bg-[#F8FAFC] hover:text-[#1E293B]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Animated Progress Bar */}
          <div className="mt-3.5">
            <div className="mb-1 flex items-center justify-between text-[11px] font-medium text-[#5C6B73]">
              <span>
                {total > 0
                  ? `${items.length} of ${total} statements interpreted`
                  : "Preparing statement breakdown..."}
              </span>
              <span className="font-mono font-semibold text-[#006BA1]">{progressPct}%</span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  isAllDone ? "bg-[#16A34A]" : "bg-[#0088CA]"
                }`}
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>
        </div>

        {/* Live Counters Row */}
        <div className="grid grid-cols-3 gap-2.5 border-b border-[#E2E8F0] bg-[#F8FAFC] px-5 py-3 sm:grid-cols-6">
          <MiniStat label="Parsed" value={summary?.total ?? items.length} tone="text-[#1E293B]" />
          <MiniStat label="Inclusion" value={incCount} tone="text-[#15803D]" />
          <MiniStat label="Exclusion" value={excCount} tone="text-[#B91C1C]" />
          <MiniStat
            label={role === "doctor" ? "Core Info" : "BASE"}
            value={baseCount}
            tone="text-[#0369A1]"
          />
          <MiniStat
            label={role === "doctor" ? "Chart & Labs" : "STRUCT"}
            value={structCount}
            tone="text-[#1D4ED8]"
          />
          <MiniStat
            label={role === "doctor" ? "Notes & Img" : "UNSTRUCT"}
            value={unstructCount}
            tone="text-[#6D28D9]"
          />
        </div>

        {/* Live Auto-Scrolling Statement Breakdown Feed */}
        <div className="flex-1 overflow-y-auto bg-[#F5F8FA] p-4">
          {streamError && items.length === 0 && (
            <div className="mb-3 rounded-lg border border-[#FCD34D] bg-[#FFFBEB] px-3 py-2 text-xs text-[#92400E]">
              {streamError}
            </div>
          )}

          {items.length === 0 ? (
            <div className="flex flex-col items-center justify-center gap-2 py-12 text-center">
              <Sparkles className="h-6 w-6 animate-pulse text-[#0088CA]" />
              <div className="text-xs font-medium text-[#334155]">
                Waiting for individual statements to stream in...
              </div>
              <div className="text-[11px] text-[#64748B]">
                Each inclusion and exclusion statement will appear below as it is analyzed.
              </div>
            </div>
          ) : (
            <div className="space-y-2">
              {items.map((item) => {
                const isInc = item.type === "INCLUSION";
                return (
                  <div
                    key={item.criterion_id}
                    className="flex items-start justify-between gap-3 rounded-lg border border-[#E2E8F0] bg-white px-3.5 py-2.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)]"
                  >
                    <div className="flex min-w-0 flex-1 items-start gap-2.5">
                      <span className="mt-0.5 shrink-0">
                        {isInc ? (
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" />
                        ) : (
                          <ShieldAlert className="h-3.5 w-3.5 text-[#DC2626]" />
                        )}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-[11px] font-bold text-[#1E293B]">
                            {item.criterion_id}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 text-[9.5px] font-semibold uppercase ${
                              isInc
                                ? "bg-[#DCFCE7] text-[#15803D]"
                                : "bg-[#FEE2E2] text-[#B91C1C]"
                            }`}
                          >
                            {isInc ? "INC" : "EXC"}
                          </span>
                          <span className="truncate text-xs font-semibold text-[#1E293B]">
                            {item.entity}
                          </span>
                        </div>
                        <p className="mt-0.5 line-clamp-1 text-[11.5px] text-[#5C6B73]">
                          {item.raw_text}
                        </p>
                      </div>
                    </div>

                    <div className="shrink-0">
                      {role === "doctor" ? (
                        <DoctorMappingBadge tag={item.routing_tag} />
                      ) : (
                        <RoutingTagBadge tag={item.routing_tag} />
                      )}
                    </div>
                  </div>
                );
              })}
              <div ref={feedEndRef} />
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-[#E2E8F0] bg-white px-5 py-2.5 text-xs text-[#64748B]">
          <span>
            {isAllDone
              ? "Ready — opening breakdown"
              : "Live protocol breakdown in progress"}
          </span>
          <button
            type="button"
            onClick={onCancel}
            className="rounded-md border border-[#CBD5E1] bg-white px-3 py-1 text-xs font-medium text-[#333333] hover:bg-[#F8FAFC]"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}

function MiniStat({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <div className="rounded-lg border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-center">
      <div className="truncate text-[9.5px] font-semibold uppercase tracking-wide text-[#64748B]">
        {label}
      </div>
      <div className={`text-base font-bold leading-tight ${tone}`}>{value}</div>
    </div>
  );
}
