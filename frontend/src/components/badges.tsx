import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  HelpCircle,
  XCircle,
} from "lucide-react";
import type {
  CriterionStatus,
  OverallEligibility,
  PhysicianDecision,
  RoutingTag,
} from "../types";

export function ClinicalLogo() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="shrink-0"
      aria-hidden="true"
    >
      <path
        d="M12 4H20V12H28V20H20V28H12V20H4V12H12V4Z"
        stroke="#0088CA"
        strokeWidth="2.2"
        strokeLinejoin="round"
        fill="#E0F2FE"
      />
      <path
        d="M16 10V22M10 16H22"
        stroke="#0088CA"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <rect x="13.5" y="13.5" width="5" height="5" rx="1" fill="#0088CA" fillOpacity="0.18" />
    </svg>
  );
}

const OVERALL_ADMIN_MAP: Record<
  OverallEligibility,
  { bg: string; text: string; border: string; label: string }
> = {
  ELIGIBLE: {
    bg: "bg-[#DCFCE7]",
    text: "text-[#15803D]",
    border: "border-[#BBF7D0]",
    label: "ELIGIBLE",
  },
  NEEDS_REVIEW: {
    bg: "bg-[#FEF3C7]",
    text: "text-[#B45309]",
    border: "border-[#FCD34D]",
    label: "NEEDS REVIEW",
  },
  EXCLUDED: {
    bg: "bg-[#FEE2E2]",
    text: "text-[#B91C1C]",
    border: "border-[#FECACA]",
    label: "EXCLUDED",
  },
  INELIGIBLE: {
    bg: "bg-[#FEE2E2]",
    text: "text-[#B91C1C]",
    border: "border-[#FECACA]",
    label: "INELIGIBLE",
  },
  INSUFFICIENT_DATA: {
    bg: "bg-[#F1F5F9]",
    text: "text-[#475569]",
    border: "border-[#CBD5E1]",
    label: "INSUFFICIENT",
  },
};

const OVERALL_DOCTOR_MAP: Record<
  OverallEligibility,
  { bg: string; text: string; border: string; label: string }
> = {
  ELIGIBLE: {
    bg: "bg-[#DCFCE7]",
    text: "text-[#15803D]",
    border: "border-[#BBF7D0]",
    label: "Eligible",
  },
  NEEDS_REVIEW: {
    bg: "bg-[#FEF3C7]",
    text: "text-[#B45309]",
    border: "border-[#FCD34D]",
    label: "Needs Review",
  },
  EXCLUDED: {
    bg: "bg-[#FEE2E2]",
    text: "text-[#B91C1C]",
    border: "border-[#FECACA]",
    label: "Excluded",
  },
  INELIGIBLE: {
    bg: "bg-[#FEE2E2]",
    text: "text-[#B91C1C]",
    border: "border-[#FECACA]",
    label: "Excluded",
  },
  INSUFFICIENT_DATA: {
    bg: "bg-[#F1F5F9]",
    text: "text-[#475569]",
    border: "border-[#CBD5E1]",
    label: "Pending Data",
  },
};

export function OverallStatusBadge({
  status,
  mode,
  conflictCount,
}: {
  status: OverallEligibility;
  mode: "doctor" | "admin";
  conflictCount?: number;
}) {
  const s = mode === "doctor" ? OVERALL_DOCTOR_MAP[status] : OVERALL_ADMIN_MAP[status];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-semibold tracking-wide ${s.bg} ${s.text} ${s.border}`}
    >
      {status === "NEEDS_REVIEW" && <AlertTriangle className="h-3 w-3 shrink-0" />}
      {s.label}
      {typeof conflictCount === "number" && conflictCount > 0 && status === "NEEDS_REVIEW"
        ? ` (${conflictCount} Conflict${conflictCount > 1 ? "s" : ""})`
        : null}
    </span>
  );
}

const ADMIN_CRITERION_MAP: Record<
  CriterionStatus,
  { bg: string; text: string; border: string; label: string }
> = {
  MATCH: {
    bg: "bg-[#DCFCE7]",
    text: "text-[#15803D]",
    border: "border-[#BBF7D0]",
    label: "MATCH",
  },
  NO_MATCH: {
    bg: "bg-[#DCFCE7]/50",
    text: "text-[#166534]",
    border: "border-[#BBF7D0]",
    label: "NO_MATCH",
  },
  CONFLICT: {
    bg: "bg-[#FEF3C7]",
    text: "text-[#B45309]",
    border: "border-[#FCD34D]",
    label: "CONFLICT",
  },
  INSUFFICIENT_DATA: {
    bg: "bg-[#F1F5F9]",
    text: "text-[#475569]",
    border: "border-[#CBD5E1]",
    label: "INSUFFICIENT_DATA",
  },
};

export function AdminCriterionBadge({
  status,
  isExclusion,
}: {
  status: CriterionStatus;
  isExclusion?: boolean;
}) {
  const base = ADMIN_CRITERION_MAP[status];
  const isBadExclusion = isExclusion && status === "MATCH";
  const style = isBadExclusion
    ? { bg: "bg-[#FEE2E2]", text: "text-[#B91C1C]", border: "border-[#FECACA]", label: "MATCH" }
    : status === "NO_MATCH" && !isExclusion
    ? { bg: "bg-[#FEE2E2]", text: "text-[#B91C1C]", border: "border-[#FECACA]", label: "NO_MATCH" }
    : base;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[10px] font-semibold tracking-wide ${style.bg} ${style.text} ${style.border}`}
    >
      {status === "CONFLICT" && <AlertTriangle className="h-3 w-3 shrink-0" />}
      {style.label}
    </span>
  );
}

export function DoctorCriterionBadge({
  status,
  isExclusion,
}: {
  status: CriterionStatus;
  isExclusion?: boolean;
}) {
  let label = "Pending Data";
  let classes = "bg-[#F1F5F9] text-[#475569] border-[#CBD5E1]";
  let Icon = HelpCircle;

  if (status === "CONFLICT") {
    label = "Conflict";
    classes = "bg-[#FEF3C7] text-[#B45309] border-[#FCD34D]";
    Icon = AlertTriangle;
  } else if (status === "INSUFFICIENT_DATA") {
    label = "Pending Data";
    classes = "bg-[#F1F5F9] text-[#475569] border-[#CBD5E1]";
    Icon = Clock;
  } else if (isExclusion) {
    if (status === "NO_MATCH") {
      label = "Eligible";
      classes = "bg-[#DCFCE7] text-[#15803D] border-[#BBF7D0]";
      Icon = CheckCircle2;
    } else {
      label = "Not Met";
      classes = "bg-[#FEE2E2] text-[#B91C1C] border-[#FECACA]";
      Icon = XCircle;
    }
  } else {
    if (status === "MATCH") {
      label = "Eligible";
      classes = "bg-[#DCFCE7] text-[#15803D] border-[#BBF7D0]";
      Icon = CheckCircle2;
    } else {
      label = "Not Met";
      classes = "bg-[#FEE2E2] text-[#B91C1C] border-[#FECACA]";
      Icon = XCircle;
    }
  }

  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-semibold ${classes}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      {label}
    </span>
  );
}

export function RoutingTagBadge({
  tag,
  escalated,
  overridden,
}: {
  tag: RoutingTag;
  escalated?: boolean;
  overridden?: boolean;
}) {
  if (escalated && !overridden) {
    return (
      <span className="inline-flex items-center rounded border border-[#FCD34D] bg-[#FEF3C7] px-2 py-0.5 text-[10px] font-semibold tracking-wide text-[#B45309]">
        ESCALATED
      </span>
    );
  }
  const styles: Record<RoutingTag, string> = {
    BASE_PRESCREEN: "border-[#BAE6FD] bg-[#E0F2FE] text-[#0369A1]",
    STRUCTURED: "border-[#CBD5E1] bg-[#EFF6FF] text-[#1D4ED8]",
    UNSTRUCTURED: "border-[#DDD6FE] bg-[#F5F3FF] text-[#6D28D9]",
  };
  return (
    <span className="inline-flex flex-wrap items-center gap-1">
      <span
        className={`inline-flex items-center rounded border px-2 py-0.5 text-[10px] font-semibold tracking-wide ${styles[tag]}`}
      >
        {tag}
      </span>
      {overridden && (
        <span className="inline-flex items-center rounded border border-[#F59E0B]/60 bg-[#FEF3C7] px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-[#B45309]">
          Manual
        </span>
      )}
    </span>
  );
}

export function DoctorMappingBadge({
  tag,
  overridden,
}: {
  tag: RoutingTag;
  overridden?: boolean;
}) {
  const styles: Record<RoutingTag, { classes: string; label: string }> = {
    BASE_PRESCREEN: {
      classes: "border-[#BAE6FD] bg-[#E0F2FE] text-[#0369A1]",
      label: "Core Demographics",
    },
    STRUCTURED: {
      classes: "border-[#BFDBFE] bg-[#EFF6FF] text-[#1D4ED8]",
      label: "Medical Chart & Labs",
    },
    UNSTRUCTURED: {
      classes: "border-[#DDD6FE] bg-[#F5F3FF] text-[#6D28D9]",
      label: "Clinical Notes & Imaging",
    },
  };
  const s = styles[tag];
  return (
    <span className="inline-flex flex-wrap items-center gap-1">
      <span
        className={`inline-flex items-center rounded border px-2 py-0.5 text-[10.5px] font-medium ${s.classes}`}
      >
        {s.label}
      </span>
      {overridden && (
        <span className="inline-flex items-center rounded border border-[#F59E0B]/60 bg-[#FEF3C7] px-1.5 py-0.5 text-[9.5px] font-semibold text-[#B45309]">
          Edited
        </span>
      )}
    </span>
  );
}

export function ConflictsPill({ count }: { count: number }) {
  if (count === 0) {
    return (
      <span className="inline-flex h-5 min-w-[20px] items-center justify-center rounded-full bg-[#F1F5F9] px-1.5 text-[11px] font-medium text-[#64748B]">
        0
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-[#FCD34D] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-semibold text-[#B45309]">
      <AlertTriangle className="h-3 w-3 shrink-0" />
      {count} Conflict{count > 1 ? "s" : ""}
    </span>
  );
}

export function DecisionPill({ decision }: { decision: PhysicianDecision }) {
  if (decision === "CONFIRMED_ELIGIBLE") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-[#86EFAC] bg-[#DCFCE7] px-2 py-0.5 text-[10px] font-semibold text-[#15803D]">
        <CheckCircle2 className="h-3 w-3" />
        MD Confirmed
      </span>
    );
  }
  if (decision === "EXCLUDED") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-[#FCA5A5] bg-[#FEE2E2] px-2 py-0.5 text-[10px] font-semibold text-[#B91C1C]">
        <XCircle className="h-3 w-3" />
        MD Excluded
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded border border-[#BAE6FD] bg-[#E0F2FE] px-2 py-0.5 text-[10px] font-semibold text-[#0369A1]">
      <Clock className="h-3 w-3" />
      Lab Requested
    </span>
  );
}

export function ViewPdfButton({
  docId,
  onOpenPdf,
}: {
  docId?: string;
  onOpenPdf?: (docId: string) => void;
}) {
  if (!docId) return null;
  if (onOpenPdf) {
    return (
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onOpenPdf(docId);
        }}
        className="inline-flex shrink-0 items-center gap-1 rounded-md border border-[#CBD5E1] bg-white px-2 py-0.5 text-[10.5px] font-semibold text-[#006BA1] transition-colors hover:border-[#0088CA] hover:bg-[#F0F9FF]"
        title={`View PDF for ${docId}`}
      >
        <FileText className="h-3 w-3" />
        View PDF
      </button>
    );
  }
  return (
    <a
      href={`/api/documents/${encodeURIComponent(docId)}/pdf`}
      target="_blank"
      rel="noopener noreferrer"
      onClick={(e) => e.stopPropagation()}
      className="inline-flex shrink-0 items-center gap-1 rounded-md border border-[#CBD5E1] bg-white px-2 py-0.5 text-[10.5px] font-semibold text-[#006BA1] transition-colors hover:border-[#0088CA] hover:bg-[#F0F9FF]"
      title={`Open PDF for ${docId}`}
    >
      <FileText className="h-3 w-3" />
      View PDF
      <ExternalLink className="h-2.5 w-2.5 opacity-70" />
    </a>
  );
}

export function HighlightedText({
  text,
  terms,
}: {
  text: string;
  terms: string[];
}) {
  if (!terms.length) return <>{text}</>;
  const escaped = terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const regex = new RegExp(`(${escaped.join("|")})`, "gi");
  const parts = text.split(regex);
  return (
    <>
      {parts.map((part, i) => {
        const isMatch = terms.some((t) => t.toLowerCase() === part.toLowerCase());
        return isMatch ? (
          <mark
            key={i}
            className="rounded bg-[#FEF08A]/70 px-0.5 text-[#333333]"
          >
            {part}
          </mark>
        ) : (
          <React.Fragment key={i}>{part}</React.Fragment>
        );
      })}
    </>
  );
}
