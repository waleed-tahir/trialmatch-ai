import {
  Activity,
  AlertTriangle,
  ClipboardList,
  HeartPulse,
  MapPin,
  Phone,
  Pill,
  ShieldCheck,
  Stethoscope,
  Syringe,
  User,
  Users,
} from "lucide-react";
import type { PatientProfile, UserRole } from "../types";

interface PatientEhrProfileProps {
  profile: PatientProfile;
  role: UserRole;
}

function abnormalBadge(flag?: string) {
  const f = (flag || "").toUpperCase();
  if (f === "HIGH") {
    return (
      <span className="rounded border border-[#FECACA] bg-[#FEE2E2] px-1.5 py-0.5 text-[10px] font-semibold text-[#B91C1C]">
        HIGH
      </span>
    );
  }
  if (f === "LOW") {
    return (
      <span className="rounded border border-[#FCD34D] bg-[#FEF3C7] px-1.5 py-0.5 text-[10px] font-semibold text-[#B45309]">
        LOW
      </span>
    );
  }
  return (
    <span className="rounded border border-[#BBF7D0] bg-[#DCFCE7] px-1.5 py-0.5 text-[10px] font-semibold text-[#15803D]">
      NORMAL
    </span>
  );
}

function severityBadge(severity?: string) {
  const s = (severity || "").toLowerCase();
  if (s === "severe" || s === "high") {
    return (
      <span className="rounded border border-[#FECACA] bg-[#FEE2E2] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#B91C1C]">
        {severity}
      </span>
    );
  }
  if (s === "moderate") {
    return (
      <span className="rounded border border-[#FCD34D] bg-[#FEF3C7] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#B45309]">
        {severity}
      </span>
    );
  }
  return (
    <span className="rounded border border-[#E2E8F0] bg-[#F1F5F9] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#475569]">
      {severity || "mild"}
    </span>
  );
}

function statusPill(status?: string) {
  const s = (status || "active").toLowerCase();
  const isOk = s === "active" || s === "completed";
  return (
    <span
      className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold capitalize ${
        isOk
          ? "border-[#BBF7D0] bg-[#F0FDF4] text-[#15803D]"
          : "border-[#E2E8F0] bg-[#F1F5F9] text-[#475569]"
      }`}
    >
      {status || "active"}
    </span>
  );
}

export function PatientEhrProfile({ profile, role }: PatientEhrProfileProps) {
  const isAdmin = role === "admin";
  const conditions = profile.conditions ?? [];
  const medications = profile.medications ?? [];
  const allergies = profile.allergies ?? [];
  const vitals = profile.vitals;
  const labs = profile.labs ?? [];
  const procedures = profile.procedures ?? [];
  const social = profile.social_history;
  const family = profile.family_history ?? [];
  const immunizations = profile.immunizations ?? [];

  return (
    <div className="space-y-4">
      {/* Demographics & Registration */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#F1F5F9] pb-3">
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-[#0088CA]" />
            <h3 className="text-[15px] font-semibold text-[#1E293B]">
              Demographics &amp; Registration
            </h3>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {profile.mrn && (
              <span className="rounded-md border border-[#BAE6FD] bg-[#F0F9FF] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#0369A1]">
                {profile.mrn}
              </span>
            )}
            {isAdmin && profile.persona && (
              <span className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-0.5 font-mono text-[10.5px] text-[#475569]">
                {profile.persona}
              </span>
            )}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <InfoCell label="Date of Birth" value={profile.birth_date || "—"} />
          <InfoCell label="Biological Sex" value={profile.biological_sex || profile.gender || "—"} />
          <InfoCell label="Gender Identity" value={profile.gender_identity || profile.gender || "—"} />
          <InfoCell label="Race / Ethnicity" value={profile.race_ethnicity || "—"} />
          <InfoCell label="Insurance" value={profile.insurance_type || "—"} />
          <InfoCell
            label="Location"
            value={profile.city_state || "—"}
            icon={<MapPin className="h-3 w-3 text-[#64748B]" />}
          />
          <InfoCell
            label="Phone"
            value={profile.phone_synthetic || "—"}
            icon={<Phone className="h-3 w-3 text-[#64748B]" />}
          />
          <InfoCell label="Patient ID" value={profile.patient_id} mono />
        </div>
      </section>

      {/* Allergies Banner Card */}
      <section
        className={`rounded-xl border p-4 ${
          allergies.length === 0
            ? "border-[#BBF7D0] bg-[#F0FDF4]"
            : "border-[#FCD34D] bg-[#FFFBEB]"
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {allergies.length === 0 ? (
              <ShieldCheck className="h-4 w-4 text-[#16A34A]" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-[#D97706]" />
            )}
            <h3
              className={`text-sm font-semibold ${
                allergies.length === 0 ? "text-[#15803D]" : "text-[#92400E]"
              }`}
            >
              Allergies &amp; Adverse Reactions
            </h3>
          </div>
          {allergies.length === 0 && (
            <span className="rounded-md border border-[#86EFAC] bg-white px-2.5 py-0.5 text-xs font-semibold text-[#15803D]">
              NKDA — No Known Drug Allergies
            </span>
          )}
        </div>

        {allergies.length > 0 && (
          <div className="mt-3 grid grid-cols-1 gap-2.5 md:grid-cols-2">
            {allergies.map((al, i) => (
              <div
                key={`${al.substance}-${i}`}
                className="rounded-lg border border-[#F59E0B]/40 bg-white px-3.5 py-2.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-[#1E293B]">{al.substance}</span>
                  <div className="flex items-center gap-1.5">
                    {isAdmin && al.code && (
                      <span className="rounded bg-[#F1F5F9] px-1.5 py-0.5 font-mono text-[10px] text-[#475569]">
                        {al.code}
                      </span>
                    )}
                    {severityBadge(al.severity)}
                  </div>
                </div>
                <div className="mt-1 text-[#5C6B73]">
                  <span className="capitalize">{al.category || "allergy"}</span>
                  {al.reaction ? ` · Reaction: ${al.reaction}` : ""}
                  {al.status ? ` · ${al.status}` : ""}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Vitals Snapshot */}
      {vitals && (
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#F1F5F9] pb-3">
            <div className="flex items-center gap-2">
              <HeartPulse className="h-4 w-4 text-[#DC2626]" />
              <h3 className="text-[15px] font-semibold text-[#1E293B]">Vital Signs</h3>
            </div>
            {vitals.date && (
              <span className="text-xs text-[#64748B]">Recorded: {vitals.date}</span>
            )}
          </div>

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            <VitalCard
              label="Blood Pressure"
              value={
                vitals.bp_systolic && vitals.bp_diastolic
                  ? `${vitals.bp_systolic}/${vitals.bp_diastolic}`
                  : "—"
              }
              unit={vitals.bp_unit || "mmHg"}
            />
            <VitalCard
              label="Heart Rate"
              value={vitals.heart_rate != null ? String(vitals.heart_rate) : "—"}
              unit="bpm"
            />
            <VitalCard
              label="Temp"
              value={vitals.temperature_c != null ? String(vitals.temperature_c) : "—"}
              unit="°C"
            />
            <VitalCard
              label="SpO₂"
              value={vitals.spo2_pct != null ? `${vitals.spo2_pct}%` : "—"}
              unit="room air"
            />
            <VitalCard
              label="Height"
              value={vitals.height_cm != null ? String(vitals.height_cm) : "—"}
              unit="cm"
            />
            <VitalCard
              label="Weight"
              value={vitals.weight_kg != null ? String(vitals.weight_kg) : "—"}
              unit="kg"
            />
            <VitalCard
              label="BMI"
              value={vitals.bmi != null ? String(vitals.bmi) : "—"}
              unit="kg/m²"
            />
          </div>

          {vitals.ecg_summary && (
            <div className="mt-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2 text-xs text-[#334155]">
              <span className="font-semibold text-[#1E293B]">ECG Summary:</span>{" "}
              {vitals.ecg_summary}
            </div>
          )}
        </section>
      )}

      {/* Conditions & Medications */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Conditions */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
            <Stethoscope className="h-4 w-4 text-[#DC2626]" />
            <h3 className="text-[14.5px] font-semibold text-[#1E293B]">
              Conditions &amp; Diagnoses ({conditions.length})
            </h3>
          </div>
          {conditions.length === 0 ? (
            <p className="mt-3 text-xs text-[#64748B]">No active conditions recorded.</p>
          ) : (
            <div className="mt-3 space-y-2.5">
              {conditions.map((c, i) => (
                <div
                  key={`${c.name}-${i}`}
                  className="flex items-start justify-between gap-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2.5"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-[#1E293B]">{c.name}</div>
                    <div className="mt-0.5 text-[11px] text-[#64748B]">
                      {c.diagnosed_date ? `Diagnosed: ${c.diagnosed_date}` : "Date not recorded"}
                      {isAdmin && c.code && (
                        <span className="ml-2 font-mono text-[#0369A1]">ICD-10 {c.code}</span>
                      )}
                    </div>
                  </div>
                  {statusPill(c.status)}
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Medications */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
            <Pill className="h-4 w-4 text-[#0088CA]" />
            <h3 className="text-[14.5px] font-semibold text-[#1E293B]">
              Medications ({medications.length})
            </h3>
          </div>
          {medications.length === 0 ? (
            <p className="mt-3 text-xs text-[#64748B]">No active medications recorded.</p>
          ) : (
            <div className="mt-3 space-y-2.5">
              {medications.map((m, i) => (
                <div
                  key={`${m.name}-${i}`}
                  className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3.5 py-2.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#1E293B]">
                      {m.name}
                      {m.dosage ? (
                        <span className="ml-1.5 font-normal text-[#475569]">· {m.dosage}</span>
                      ) : null}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {isAdmin && m.code && (
                        <span className="rounded bg-[#EFF6FF] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[#1D4ED8]">
                          RxNorm {m.code}
                        </span>
                      )}
                      {statusPill(m.status)}
                    </div>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-[#64748B]">
                    {m.frequency && <span>{m.frequency}</span>}
                    {m.route && <span>Route: {m.route}</span>}
                    {typeof m.refills === "number" && <span>Refills: {m.refills}</span>}
                    {m.start_date && <span>Started: {m.start_date}</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Laboratory Results Table */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white">
        <div className="flex items-center gap-2 border-b border-[#E2E8F0] px-5 py-3.5">
          <Activity className="h-4 w-4 text-[#0088CA]" />
          <h3 className="text-[15px] font-semibold text-[#1E293B]">
            Laboratory Results ({labs.length})
          </h3>
        </div>
        {labs.length === 0 ? (
          <p className="px-5 py-6 text-xs text-[#64748B]">No laboratory results recorded.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E2E8F0] bg-[#F8FAFC] text-[#5C6B73]">
                  <th className="px-5 py-2.5 font-medium">Test</th>
                  {isAdmin && <th className="px-4 py-2.5 font-medium">LOINC</th>}
                  <th className="px-4 py-2.5 font-medium">Result</th>
                  <th className="px-4 py-2.5 font-medium">Reference Range</th>
                  <th className="px-4 py-2.5 font-medium">Flag</th>
                  <th className="px-5 py-2.5 text-right font-medium">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1F5F9]">
                {labs.map((l, i) => (
                  <tr key={`${l.name}-${l.date}-${i}`} className="hover:bg-[#F8FAFC]">
                    <td className="px-5 py-2.5 font-semibold text-[#1E293B]">{l.name}</td>
                    {isAdmin && (
                      <td className="px-4 py-2.5 font-mono text-[11px] text-[#0369A1]">
                        {l.code || "—"}
                      </td>
                    )}
                    <td className="px-4 py-2.5 font-mono font-semibold text-[#1E293B]">
                      {l.value} {l.unit || ""}
                    </td>
                    <td className="px-4 py-2.5 text-[#5C6B73]">{l.reference_range || "—"}</td>
                    <td className="px-4 py-2.5">{abnormalBadge(l.abnormal_flag)}</td>
                    <td className="px-5 py-2.5 text-right text-[#64748B]">{l.date || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Procedures, Social/Family History, Immunizations */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Procedures */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
            <ClipboardList className="h-4 w-4 text-[#475569]" />
            <h3 className="text-[14px] font-semibold text-[#1E293B]">
              Procedures ({procedures.length})
            </h3>
          </div>
          {procedures.length === 0 ? (
            <p className="mt-3 text-xs text-[#64748B]">No procedures recorded.</p>
          ) : (
            <ul className="mt-3 space-y-2 text-xs">
              {procedures.map((pr, i) => (
                <li
                  key={`${pr.name}-${i}`}
                  className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2"
                >
                  <div className="font-semibold text-[#1E293B]">{pr.name}</div>
                  <div className="mt-0.5 text-[11px] text-[#64748B]">
                    {pr.date || "Undated"}
                    {isAdmin && pr.code && (
                      <span className="ml-2 font-mono text-[#0369A1]">Code {pr.code}</span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Social & Family History */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
            <Users className="h-4 w-4 text-[#0088CA]" />
            <h3 className="text-[14px] font-semibold text-[#1E293B]">
              Social &amp; Family History
            </h3>
          </div>
          <div className="mt-3 space-y-3 text-xs">
            {social && (
              <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 space-y-1">
                <div>
                  <span className="text-[#64748B]">Smoking:</span>{" "}
                  <strong className="text-[#1E293B]">{social.smoking_status || "—"}</strong>
                  {typeof social.pack_years === "number" && social.pack_years > 0
                    ? ` (${social.pack_years} pack-yrs)`
                    : ""}
                </div>
                <div>
                  <span className="text-[#64748B]">Alcohol:</span>{" "}
                  <strong className="text-[#1E293B]">{social.alcohol_use || "—"}</strong>
                </div>
              </div>
            )}

            {family.length > 0 ? (
              <ul className="space-y-1.5">
                {family.map((fh, i) => (
                  <li
                    key={`${fh.relation}-${fh.condition}-${i}`}
                    className="flex items-center justify-between gap-2 rounded-lg border border-[#E2E8F0] bg-white px-3 py-2"
                  >
                    <span className="text-[#1E293B]">
                      <strong>{fh.relation}:</strong> {fh.condition}
                    </span>
                    {fh.age_of_onset != null && (
                      <span className="shrink-0 text-[10.5px] text-[#64748B]">
                        onset {fh.age_of_onset}y
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[#64748B]">No family history recorded.</p>
            )}
          </div>
        </section>

        {/* Immunizations */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <div className="flex items-center gap-2 border-b border-[#F1F5F9] pb-3">
            <Syringe className="h-4 w-4 text-[#16A34A]" />
            <h3 className="text-[14px] font-semibold text-[#1E293B]">
              Immunizations ({immunizations.length})
            </h3>
          </div>
          {immunizations.length === 0 ? (
            <p className="mt-3 text-xs text-[#64748B]">No immunizations recorded.</p>
          ) : (
            <ul className="mt-3 space-y-2 text-xs">
              {immunizations.map((im, i) => (
                <li
                  key={`${im.vaccine}-${i}`}
                  className="flex items-start justify-between gap-2 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2"
                >
                  <div className="min-w-0">
                    <div className="font-semibold text-[#1E293B]">{im.vaccine}</div>
                    <div className="mt-0.5 text-[11px] text-[#64748B]">
                      {im.date || "Undated"}
                      {isAdmin && im.cvx_code && (
                        <span className="ml-2 font-mono text-[#0369A1]">CVX {im.cvx_code}</span>
                      )}
                    </div>
                  </div>
                  {statusPill(im.status)}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}

function InfoCell({
  label,
  value,
  mono,
  icon,
}: {
  label: string;
  value: string;
  mono?: boolean;
  icon?: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2.5">
      <div className="text-[10.5px] font-medium uppercase tracking-wide text-[#64748B]">
        {label}
      </div>
      <div
        className={`mt-0.5 flex items-center gap-1 truncate text-xs font-semibold text-[#1E293B] ${
          mono ? "font-mono" : ""
        }`}
      >
        {icon}
        <span className="truncate">{value}</span>
      </div>
    </div>
  );
}

function VitalCard({ label, value, unit }: { label: string; value: string; unit: string }) {
  return (
    <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2.5 text-center">
      <div className="text-[10.5px] font-medium text-[#64748B]">{label}</div>
      <div className="mt-1 text-base font-bold text-[#1E293B]">{value}</div>
      <div className="text-[10px] text-[#64748B]">{unit}</div>
    </div>
  );
}
