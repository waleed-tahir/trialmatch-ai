import { useEffect, useRef, useState } from "react";
import {
  ChevronDown,
  Lock,
  ShieldCheck,
  Terminal,
  UserCheck,
} from "lucide-react";
import type {
  AdminTab,
  DoctorTab,
  TrialMetadata,
  UserRole,
} from "../types";
import { ClinicalLogo } from "./badges";

interface HeaderProps {
  role: UserRole;
  onRoleChange: (role: UserRole) => void;
  doctorTab: DoctorTab;
  onDoctorTabChange: (tab: DoctorTab) => void;
  adminTab: AdminTab;
  onAdminTabChange: (tab: AdminTab) => void;
  nctId: string;
  onNctIdChange: (val: string) => void;
  activeTrial: TrialMetadata | null;
  demoTrials: TrialMetadata[];
  modeLabel: string;
  loading: boolean;
  onRunMatching: (targetNct?: string) => void;
  lastUpdated: string | null;
}

const DOCTOR_TABS: { id: DoctorTab; label: string }[] = [
  { id: "trials", label: "Trials" },
  { id: "interpretation", label: "Trial Interpretation" },
  { id: "cohort", label: "Patient Cohort" },
  { id: "review", label: "Patient Details" },
];

const ADMIN_TABS: { id: AdminTab; label: string }[] = [
  { id: "trials", label: "Trials" },
  { id: "criteria", label: "Criteria & Routing" },
  { id: "overview", label: "Patients & Pipeline" },
  { id: "reconciliation", label: "Patient Details" },
  { id: "deployment", label: "Deployment & Stack" },
  { id: "evals", label: "Evals & Logs" },
];

export function Header({
  role,
  onRoleChange,
  doctorTab,
  onDoctorTabChange,
  adminTab,
  onAdminTabChange,
  activeTrial,
  modeLabel,
  lastUpdated,
}: HeaderProps) {
  const [roleMenuOpen, setRoleMenuOpen] = useState(false);
  const roleRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (roleRef.current && !roleRef.current.contains(e.target as Node)) {
        setRoleMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const isCloudMode = modeLabel.toLowerCase().startsWith("cloud");
  const sourceLabel = activeTrial?.source || "ClinicalTrials.gov";

  return (
    <header className="sticky top-0 z-30 border-b border-[#E2E8F0] bg-[#FFFFFF]">
      {/* Primary Top Bar */}
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-6 py-3">
        {/* Brand */}
        <div className="flex items-center gap-2.5">
          <ClinicalLogo />
          <span className="text-[19px] font-bold tracking-tight text-[#1E293B]">
            TrialMatch Clinical
          </span>
          <span className="rounded-full bg-[#F1F5F9] px-2 py-0.5 text-[11px] font-medium text-[#64748B]">
            v1.2.0
          </span>
        </div>

        {/* Right Controls */}
        <div className="flex items-center gap-3">
          {role === "admin" ? (
            <span
              className={`hidden items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium sm:inline-flex ${
                isCloudMode
                  ? "border-[#BAE6FD] bg-[#F0F9FF] text-[#006BA1]"
                  : "border-[#BAE6FD] bg-[#F0F9FF] text-[#0369A1]"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  isCloudMode ? "bg-[#0088CA]" : "bg-[#0EA5E9]"
                }`}
              />
              {modeLabel}
            </span>
          ) : (
            <span className="hidden items-center gap-1.5 rounded-full border border-[#BBF7D0] bg-[#F0FDF4] px-3 py-1 text-xs font-medium text-[#15803D] sm:inline-flex">
              <Lock className="h-3 w-3" />
              Private Session
            </span>
          )}

          {/* Role Switcher Dropdown */}
          <div className="relative" ref={roleRef}>
            <button
              type="button"
              onClick={() => setRoleMenuOpen((o) => !o)}
              className="inline-flex items-center gap-2 rounded-lg border border-[#E2E8F0] bg-white px-2.5 py-1.5 text-left transition-colors hover:border-[#CBD5E1] hover:bg-[#F8FAFC]"
            >
              <span
                className={`flex h-7 w-7 items-center justify-center rounded-full text-white ${
                  role === "doctor" ? "bg-[#0F766E]" : "bg-[#334155]"
                }`}
              >
                {role === "doctor" ? (
                  <UserCheck className="h-3.5 w-3.5" />
                ) : (
                  <Terminal className="h-3.5 w-3.5" />
                )}
              </span>
              <span className="hidden leading-tight md:block">
                <span className="block text-xs font-semibold text-[#1E293B]">
                  {role === "doctor" ? "Dr. E. Vance" : "Admin / ML Eng"}
                </span>
                <span className="block text-[10px] text-[#5C6B73]">
                  {role === "doctor" ? "Clinician" : "Developer View"}
                </span>
              </span>
              <ChevronDown className="h-3.5 w-3.5 text-[#64748B]" />
            </button>

            {roleMenuOpen && (
              <div className="absolute right-0 top-[calc(100%+6px)] z-40 w-64 rounded-xl border border-[#E2E8F0] bg-white p-1.5 shadow-lg">
                <div className="px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#64748B]">
                  Switch Workspace Role
                </div>
                <button
                  type="button"
                  onClick={() => {
                    onRoleChange("doctor");
                    setRoleMenuOpen(false);
                  }}
                  className={`flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors ${
                    role === "doctor" ? "bg-[#F0FDFA] text-[#0F766E]" : "hover:bg-[#F5F8FA]"
                  }`}
                >
                  <UserCheck className="mt-0.5 h-4 w-4 shrink-0" />
                  <div>
                    <div className="text-xs font-semibold text-[#1E293B]">Doctor View</div>
                    <div className="text-[11px] text-[#5C6B73]">
                      Dr. E. Vance — Clean clinical review
                    </div>
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onRoleChange("admin");
                    setRoleMenuOpen(false);
                  }}
                  className={`mt-1 flex w-full items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors ${
                    role === "admin" ? "bg-[#F0F9FF] text-[#006BA1]" : "hover:bg-[#F5F8FA]"
                  }`}
                >
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
                  <div>
                    <div className="text-xs font-semibold text-[#1E293B]">
                      Admin / Developer View
                    </div>
                    <div className="text-[11px] text-[#5C6B73]">
                      Full diagnostics, logs, and metrics
                    </div>
                  </div>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Secondary Underlined Tab Bar */}
      <div className="border-t border-[#F1F5F9] bg-white">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 px-6">
          <nav className="-mb-px flex items-center gap-6 overflow-x-auto" aria-label="Workspace navigation">
            {role === "doctor"
              ? DOCTOR_TABS.map((t) => {
                  const active = doctorTab === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => onDoctorTabChange(t.id)}
                      className={`whitespace-nowrap border-b-2 py-3 text-[13.5px] font-medium transition-colors ${
                        active
                          ? "border-[#0088CA] text-[#0088CA]"
                          : "border-transparent text-[#5C6B73] hover:text-[#1E293B]"
                      }`}
                    >
                      {t.label}
                    </button>
                  );
                })
              : ADMIN_TABS.map((t) => {
                  const active = adminTab === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => onAdminTabChange(t.id)}
                      className={`whitespace-nowrap border-b-2 py-3 text-[13.5px] font-medium transition-colors ${
                        active
                          ? "border-[#0088CA] text-[#0088CA]"
                          : "border-transparent text-[#5C6B73] hover:text-[#1E293B]"
                      }`}
                    >
                      {t.label}
                    </button>
                  );
                })}
          </nav>

          <div className="hidden py-2.5 text-xs text-[#64748B] sm:block">
            Last updated: {lastUpdated || "Not yet screened"} · Source: {sourceLabel}
          </div>
        </div>
      </div>
    </header>
  );
}
