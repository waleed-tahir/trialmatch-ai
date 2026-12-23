import { useEffect, useMemo, useState } from "react";
import { Play } from "lucide-react";
import type {
  AdminTab,
  CriterionOverride,
  DoctorTab,
  HealthInfo,
  PatientMatchResult,
  PhysicianDecision,
  PipelineResult,
  RoutingTag,
  TrialMetadata,
  UserRole,
} from "./types";
import { Header } from "./components/Header";
import { TrialsListingPage } from "./components/TrialsListingPage";
import { DoctorCohortView } from "./components/DoctorCohortView";
import { DoctorTrialInterpretation } from "./components/DoctorTrialInterpretation";
import { AdminOverview } from "./components/AdminOverview";
import { AdminCriteriaRouting } from "./components/AdminCriteriaRouting";
import { AdminDeploymentStack } from "./components/AdminDeploymentStack";
import { AdminEvalsLogs } from "./components/AdminEvalsLogs";
import { PatientDetailsPage } from "./components/PatientDetailsPage";
import { InterpretationStreamOverlay } from "./components/InterpretationStreamOverlay";
import {
  IS_GITHUB_PAGES,
  apiFetchDemoTrials,
  apiFetchHealth,
  apiFetchTrial,
  apiRunMatch,
} from "./utils/demoApi";

export default function App() {
  const [role, setRole] = useState<UserRole>("doctor");
  // Start on Stage 1: Trials Listing Page
  const [doctorTab, setDoctorTab] = useState<DoctorTab>("trials");
  const [adminTab, setAdminTab] = useState<AdminTab>("trials");

  const [nctId, setNctId] = useState("NCT05123456");
  const [demoTrials, setDemoTrials] = useState<TrialMetadata[]>([]);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [forceFallback, setForceFallback] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PipelineResult | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [lastLatencyMs, setLastLatencyMs] = useState<number>(0);

  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const [decisions, setDecisions] = useState<Record<string, PhysicianDecision>>({});
  const [criterionOverrides, setCriterionOverrides] = useState<
    Record<string, CriterionOverride>
  >({});
  const [rerunningKeys, setRerunningKeys] = useState<Record<string, boolean>>({});
  const [rerunTimes, setRerunTimes] = useState<Record<string, string>>({});
  const [streamNctId, setStreamNctId] = useState<string | null>(null);
  const [streamMatchReady, setStreamMatchReady] = useState(false);
  const [streamDestination, setStreamDestination] = useState<"interpretation" | "patients">(
    "interpretation"
  );

  useEffect(() => {
    apiFetchHealth()
      .then((d) => {
        if (d?.status) setHealth(d as unknown as HealthInfo);
      })
      .catch(() => {});

    apiFetchDemoTrials()
      .then((list) => {
        if (Array.isArray(list)) {
          setDemoTrials(list);
          if (list[0]?.nct_id) setNctId(list[0].nct_id);
        }
      })
      .catch(() => {});
  }, []);

  // Derive flat routing overrides map for quick lookup in Overview / Details
  const mappingOverrides: Record<string, RoutingTag> = useMemo(() => {
    const map: Record<string, RoutingTag> = {};
    for (const [cid, ov] of Object.entries(criterionOverrides)) {
      if (ov.routing_tag) map[cid] = ov.routing_tag;
    }
    return map;
  }, [criterionOverrides]);

  async function runMatching(
    targetNct?: string,
    navigateTo?: "interpretation" | "patients",
    preserveOverrides = false
  ) {
    const id = (targetNct ?? nctId).trim().toUpperCase();
    if (!id) return;
    setLoading(true);
    setError(null);
    const t0 = performance.now();
    try {
      const data = await apiRunMatch(id, true, role === "admin" ? forceFallback : false);
      setLastLatencyMs(Math.round(performance.now() - t0));
      setResult(data);
      setNctId(data.trial.nct_id);
      if (!preserveOverrides) {
        setCriterionOverrides({});
      }
      setRerunTimes({});
      setLastUpdated(
        new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      );
      const firstConflict = data.patients.find((p) => p.conflict_count > 0);
      setSelectedPatientId(firstConflict?.patient_id ?? data.patients[0]?.patient_id ?? null);

      if (navigateTo === "interpretation") {
        if (role === "doctor") setDoctorTab("interpretation");
        else setAdminTab("criteria");
      } else if (navigateTo === "patients") {
        if (role === "doctor") setDoctorTab("cohort");
        else setAdminTab("overview");
      } else if (doctorTab === "trials" && role === "doctor") {
        setDoctorTab("cohort");
      } else if (adminTab === "trials" && role === "admin") {
        setAdminTab("overview");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function startStreamingInterpret(
    targetNct: string,
    destination: "interpretation" | "patients" = "interpretation"
  ) {
    const id = targetNct.trim().toUpperCase();
    if (!id) return;
    setNctId(id);
    setError(null);
    setStreamDestination(destination);
    setStreamMatchReady(false);
    setStreamNctId(id);
    const t0 = performance.now();
    try {
      const data = await apiRunMatch(id, true, role === "admin" ? forceFallback : false);
      setLastLatencyMs(Math.round(performance.now() - t0));
      setResult(data);
      setNctId(data.trial.nct_id);
      setCriterionOverrides({});
      setRerunTimes({});
      setLastUpdated(
        new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      );
      const firstConflict = data.patients.find((p) => p.conflict_count > 0);
      setSelectedPatientId(firstConflict?.patient_id ?? data.patients[0]?.patient_id ?? null);
      setStreamMatchReady(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setStreamNctId(null);
      setStreamMatchReady(false);
    }
  }

  function handleStreamFinished() {
    setStreamNctId(null);
    setStreamMatchReady(false);
    if (streamDestination === "patients") {
      if (role === "doctor") setDoctorTab("cohort");
      else setAdminTab("overview");
    } else {
      if (role === "doctor") setDoctorTab("interpretation");
      else setAdminTab("criteria");
    }
  }

  function handleStreamCancel() {
    setStreamNctId(null);
    setStreamMatchReady(false);
  }

  async function handleAddCustomTrial(customId: string) {
    setError(null);
    const existing = demoTrials.find((t) => t.nct_id.toUpperCase() === customId.toUpperCase());
    if (existing) {
      setNctId(existing.nct_id);
      return;
    }
    try {
      const trial = await apiFetchTrial(customId);
      setDemoTrials((prev) => [trial, ...prev]);
      setNctId(trial.nct_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : `Could not load trial ${customId}.`);
    }
  }

  async function handleRerunStatement(patientId: string, criterionId: string) {
    if (!result) return;
    const key = `${patientId}:${criterionId}`;
    setRerunningKeys((prev) => ({ ...prev, [key]: true }));
    setError(null);
    try {
      const fresh = await apiRunMatch(
        result.trial.nct_id,
        true,
        role === "admin" ? forceFallback : false
      );
      const freshPatient = fresh.patients.find((p) => p.patient_id === patientId);
      const freshCrit = freshPatient?.criteria_results.find(
        (c) => c.criterion_id === criterionId
      );

      if (freshCrit) {
        setResult((prev) => {
          if (!prev) return prev;
          return {
            ...prev,
            patients: prev.patients.map((p) => {
              if (p.patient_id !== patientId) return p;
              const nextCriteria = p.criteria_results.map((c) =>
                c.criterion_id === criterionId ? freshCrit : c
              );
              const inclusionMatched = nextCriteria.filter(
                (c) => c.type === "INCLUSION" && c.status === "MATCH"
              ).length;
              const exclusionsTriggered = nextCriteria.filter(
                (c) => c.type === "EXCLUSION" && c.status === "MATCH"
              ).length;
              const conflictCount = nextCriteria.filter((c) => c.status === "CONFLICT").length;
              const insuffCount = nextCriteria.filter(
                (c) => c.status === "INSUFFICIENT_DATA"
              ).length;
              return {
                ...p,
                criteria_results: nextCriteria,
                inclusion_matched: inclusionMatched,
                exclusions_triggered: exclusionsTriggered,
                conflict_count: conflictCount,
                insufficient_data_count: insuffCount,
              };
            }),
          };
        });
      }

      const nowStr = new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });
      setRerunTimes((prev) => ({ ...prev, [key]: nowStr }));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRerunningKeys((prev) => {
        const next = { ...prev };
        delete next[key];
        return next;
      });
    }
  }

  function handleUpdateOverride(criterionId: string, patch: Partial<CriterionOverride>) {
    const base = result?.classified_criteria.find(
      (c) => c.criterion.criterion_id === criterionId
    );
    setCriterionOverrides((prev) => {
      const merged: CriterionOverride = { ...prev[criterionId], ...patch };
      // Clean fields that match original parsed values
      if (base) {
        if (merged.routing_tag === base.routing_tag) delete merged.routing_tag;
        if (merged.category === base.criterion.category) delete merged.category;
        if (merged.entity === base.criterion.entity) delete merged.entity;
        if (merged.operator === base.criterion.operator) delete merged.operator;
        if (merged.unit === base.criterion.unit) delete merged.unit;
        if (merged.timeframe === base.criterion.timeframe) delete merged.timeframe;
      }
      if (Object.keys(merged).length === 0) {
        const copy = { ...prev };
        delete copy[criterionId];
        return copy;
      }
      return { ...prev, [criterionId]: merged };
    });
  }

  function handleSetMapping(criterionId: string, nextTag: RoutingTag) {
    handleUpdateOverride(criterionId, { routing_tag: nextTag });
  }

  function handleResetOverride(criterionId: string) {
    setCriterionOverrides((prev) => {
      const copy = { ...prev };
      delete copy[criterionId];
      return copy;
    });
  }

  function handleResetMapping(criterionId: string) {
    setCriterionOverrides((prev) => {
      const existing = prev[criterionId];
      if (!existing) return prev;
      const updated = { ...existing };
      delete updated.routing_tag;
      if (Object.keys(updated).length === 0) {
        const copy = { ...prev };
        delete copy[criterionId];
        return copy;
      }
      return { ...prev, [criterionId]: updated };
    });
  }

  function handleResetAllOverrides() {
    setCriterionOverrides({});
  }

  const selectedPatient: PatientMatchResult | null = useMemo(() => {
    if (!result) return null;
    if (selectedPatientId) {
      const found = result.patients.find((p) => p.patient_id === selectedPatientId);
      if (found) return found;
    }
    return result.patients[0] ?? null;
  }, [result, selectedPatientId]);

  function handleDecision(patientId: string, decision: PhysicianDecision) {
    setDecisions((prev) => ({ ...prev, [patientId]: decision }));
  }

  function handleRoleChange(nextRole: UserRole) {
    setRole(nextRole);
    if (nextRole === "doctor") {
      if (adminTab === "trials") setDoctorTab("trials");
      if (adminTab === "criteria") setDoctorTab("interpretation");
      if (adminTab === "overview") setDoctorTab("cohort");
      if (adminTab === "reconciliation") setDoctorTab("review");
    } else {
      if (doctorTab === "trials") setAdminTab("trials");
      if (doctorTab === "interpretation") setAdminTab("criteria");
      if (doctorTab === "cohort") setAdminTab("overview");
      if (doctorTab === "review") setAdminTab("reconciliation");
    }
  }

  const modeLabel = health?.mode_label || "Sovereign: Local LLM";

  const showTrialsPage =
    (role === "doctor" && doctorTab === "trials") ||
    (role === "admin" && adminTab === "trials");

  return (
    <div className="min-h-screen bg-[#F5F8FA] text-[#333333]">
      <Header
        role={role}
        onRoleChange={handleRoleChange}
        doctorTab={doctorTab}
        onDoctorTabChange={setDoctorTab}
        adminTab={adminTab}
        onAdminTabChange={setAdminTab}
        nctId={nctId}
        onNctIdChange={setNctId}
        activeTrial={result?.trial ?? null}
        demoTrials={demoTrials}
        modeLabel={modeLabel}
        loading={loading}
        onRunMatching={(target) => runMatching(target, "patients")}
        lastUpdated={lastUpdated}
      />

      <main className="mx-auto max-w-[1440px] px-6 py-5">
        {IS_GITHUB_PAGES && (
          <div className="mb-4 rounded-xl border border-[#BAE6FD] bg-[#F0F9FF] px-4 py-2.5 text-xs text-[#0369A1]">
            <strong>Static Cached Demo Mode:</strong> Hosted on GitHub Pages using pre-computed synthetic JSON snapshots and embedded base64 PDFs — no live Neo4j, Milvus, or LLM executes in this browser demo. Run locally with Docker Compose for live hybrid execution.
          </div>
        )}
        {error && (
          <div className="mb-4 rounded-xl border border-[#FECACA] bg-[#FEE2E2] px-4 py-3 text-sm text-[#B91C1C]">
            {error}
          </div>
        )}

        {/* Stage 1: Trials Listing Page */}
        {showTrialsPage ? (
          <TrialsListingPage
            role={role}
            trials={demoTrials}
            activeNctId={result?.trial.nct_id ?? null}
            loadingMatch={loading}
            onAddCustomTrial={handleAddCustomTrial}
            onOpenInterpretation={(id) => {
              if (result?.trial.nct_id === id) {
                if (role === "doctor") setDoctorTab("interpretation");
                else setAdminTab("criteria");
              } else {
                startStreamingInterpret(id, "interpretation");
              }
            }}
            onRunScreening={(id) => {
              startStreamingInterpret(id, "patients");
            }}
          />
        ) : role === "admin" && adminTab === "deployment" ? (
          <AdminDeploymentStack health={health} result={result} />
        ) : !result && !loading ? (
          <div className="rounded-xl border border-[#E2E8F0] bg-white px-6 py-12 text-center">
            <h2 className="text-lg font-semibold text-[#1E293B]">No Active Trial Screened Yet</h2>
            <p className="mx-auto mt-1.5 max-w-md text-sm text-[#5C6B73]">
              Open the Trials listing to select a protocol or click Run Matching to screen{" "}
              <span className="font-mono font-semibold text-[#1E293B]">{nctId}</span>.
            </p>
            <div className="mt-5 flex items-center justify-center gap-2.5">
              <button
                type="button"
                onClick={() => (role === "doctor" ? setDoctorTab("trials") : setAdminTab("trials"))}
                className="rounded-lg border border-[#CBD5E1] bg-white px-4 py-2 text-sm font-medium text-[#333333] hover:bg-[#F8FAFC]"
              >
                Browse Trials
              </button>
              <button
                type="button"
                onClick={() => runMatching(nctId, "patients")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#0088CA] px-4 py-2 text-sm font-medium text-white hover:bg-[#006BA1]"
              >
                <Play className="h-4 w-4" />
                Run Matching
              </button>
            </div>
          </div>
        ) : loading && !result ? (
          <div className="rounded-xl border border-[#E2E8F0] bg-white p-14 text-center">
            <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-[#E2E8F0] border-t-[#0088CA]" />
            <p className="mt-4 text-sm font-medium text-[#1E293B]">
              {role === "doctor"
                ? "Screening patient records against protocol criteria..."
                : "Executing hybrid screening pipeline..."}
            </p>
          </div>
        ) : result ? (
          role === "doctor" ? (
            doctorTab === "interpretation" ? (
              <DoctorTrialInterpretation
                result={result}
                criterionOverrides={criterionOverrides}
                onUpdateOverride={handleUpdateOverride}
                onResetOverride={handleResetOverride}
                onResetAllOverrides={handleResetAllOverrides}
                onRerunWithChanges={() => runMatching(result.trial.nct_id, "patients", true)}
                loading={loading}
                onOpenPatients={() => setDoctorTab("cohort")}
              />
            ) : doctorTab === "cohort" ? (
              <DoctorCohortView
                result={result}
                decisions={decisions}
                onSelectPatient={(id) => {
                  setSelectedPatientId(id);
                  setDoctorTab("review");
                }}
              />
            ) : selectedPatient ? (
              <PatientDetailsPage
                role="doctor"
                patient={selectedPatient}
                decision={decisions[selectedPatient.patient_id]}
                onDecision={handleDecision}
                mappingOverrides={mappingOverrides}
                onSetMapping={handleSetMapping}
                onResetMapping={handleResetMapping}
                rerunningKeys={rerunningKeys}
                rerunTimes={rerunTimes}
                onRerunStatement={handleRerunStatement}
                onBack={() => setDoctorTab("cohort")}
              />
            ) : null
          ) : adminTab === "criteria" ? (
            <AdminCriteriaRouting
              result={result}
              criterionOverrides={criterionOverrides}
              onUpdateOverride={handleUpdateOverride}
              onResetOverride={handleResetOverride}
              onRerunWithChanges={() => runMatching(result.trial.nct_id, "patients", true)}
              loading={loading}
            />
          ) : adminTab === "overview" ? (
            <AdminOverview
              result={result}
              decisions={decisions}
              mappingOverrides={mappingOverrides}
              forceFallback={forceFallback}
              onToggleForceFallback={setForceFallback}
              onSelectPatient={(id) => {
                setSelectedPatientId(id);
                setAdminTab("reconciliation");
              }}
            />
          ) : adminTab === "reconciliation" && selectedPatient ? (
            <PatientDetailsPage
              role="admin"
              patient={selectedPatient}
              decision={decisions[selectedPatient.patient_id]}
              onDecision={handleDecision}
              mappingOverrides={mappingOverrides}
              onSetMapping={handleSetMapping}
              onResetMapping={handleResetMapping}
              rerunningKeys={rerunningKeys}
              rerunTimes={rerunTimes}
              onRerunStatement={handleRerunStatement}
              onBack={() => setAdminTab("overview")}
            />
          ) : adminTab === "evals" ? (
            <AdminEvalsLogs result={result} lastLatencyMs={lastLatencyMs} />
          ) : null
        ) : null}
      </main>

      <InterpretationStreamOverlay
        nctId={streamNctId}
        role={role}
        matchReady={streamMatchReady}
        onFinished={handleStreamFinished}
        onCancel={handleStreamCancel}
      />
    </div>
  );
}
