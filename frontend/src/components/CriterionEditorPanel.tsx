import { useMemo, useState } from "react";
import { Plus, RotateCcw, SlidersHorizontal, X } from "lucide-react";
import type {
  ClassifiedCriterion,
  Criterion,
  CriterionOverride,
  RoutingTag,
} from "../types";
import {
  CATEGORY_OPTIONS,
  OPERATOR_OPTIONS,
  TIMEFRAME_SUGGESTIONS,
  UNIT_SUGGESTIONS,
  VOCAB_BY_CATEGORY,
} from "../data/medicalVocabulary";
import { DOCTOR_MAPPING_OPTIONS, getDoctorMappingLabel } from "../utils/clinical";
import { SearchableCombobox, type ComboboxOption } from "./SearchableCombobox";

interface CriterionEditorPanelProps {
  classified: ClassifiedCriterion;
  override?: CriterionOverride;
  mode: "doctor" | "admin";
  onUpdate: (criterionId: string, patch: Partial<CriterionOverride>) => void;
  onReset: (criterionId: string) => void;
}

export function applyCriterionOverride(
  criterion: Criterion,
  override?: CriterionOverride
): Criterion {
  if (!override) return criterion;
  return {
    ...criterion,
    category: override.category ?? criterion.category,
    entity: override.entity ?? criterion.entity,
    operator: override.operator ?? criterion.operator,
    value: override.value !== undefined ? override.value : criterion.value,
    unit: override.unit !== undefined ? override.unit : criterion.unit,
    timeframe: override.timeframe !== undefined ? override.timeframe : criterion.timeframe,
  };
}

export function CriterionEditorPanel({
  classified,
  override,
  mode,
  onUpdate,
  onReset,
}: CriterionEditorPanelProps) {
  const cid = classified.criterion.criterion_id;
  const effective = applyCriterionOverride(classified.criterion, override);
  const effectiveTag: RoutingTag = override?.routing_tag ?? classified.routing_tag;
  const isModified = Boolean(override && Object.keys(override).length > 0);
  const [listInput, setListInput] = useState("");

  const categoryOptions: ComboboxOption[] = useMemo(
    () =>
      CATEGORY_OPTIONS.map((c) => ({
        value: c.value,
        label: mode === "doctor" ? c.doctorLabel : c.label,
        sublabel: c.hint,
      })),
    [mode]
  );

  const entityOptions: ComboboxOption[] = useMemo(() => {
    const items = VOCAB_BY_CATEGORY[effective.category] ?? VOCAB_BY_CATEGORY.OTHER;
    return items.map((item) => ({
      value: item.label,
      label: item.label,
      badge: item.code ? `${item.codeSystem ?? "CODE"} ${item.code}` : undefined,
      sublabel: [
        item.description,
        item.defaultUnit ? `Unit: ${item.defaultUnit}` : "",
        item.dosages?.length ? `Dosages: ${item.dosages.join(", ")}` : "",
      ]
        .filter(Boolean)
        .join(" · "),
    }));
  }, [effective.category]);

  const activeVocabItem = useMemo(() => {
    const items = VOCAB_BY_CATEGORY[effective.category] ?? [];
    return items.find((i) => i.label.toLowerCase() === effective.entity.toLowerCase());
  }, [effective.category, effective.entity]);

  const unitOptions: ComboboxOption[] = useMemo(
    () => UNIT_SUGGESTIONS.map((u) => ({ value: u, label: u })),
    []
  );

  const timeframeOptions: ComboboxOption[] = useMemo(
    () => TIMEFRAME_SUGGESTIONS.map((t) => ({ value: t, label: t })),
    []
  );

  const operator = effective.operator || "EXISTS";
  const isBetween = operator === "BETWEEN";
  const isPresence = operator === "EXISTS" || operator === "NOT_EXISTS";
  const isList = operator === "IN";

  const minVal =
    Array.isArray(effective.value) && effective.value.length >= 1
      ? String(effective.value[0] ?? "")
      : "";
  const maxVal =
    Array.isArray(effective.value) && effective.value.length >= 2
      ? String(effective.value[1] ?? "")
      : "";
  const listValues: string[] = Array.isArray(effective.value)
    ? effective.value.map(String)
    : effective.value !== null && effective.value !== undefined && effective.value !== ""
    ? [String(effective.value)]
    : [];

  function parseInputVal(raw: string): string | number {
    if (raw === "") return "";
    const n = Number(raw);
    return !Number.isNaN(n) && /^-?\d+(\.\d+)?$/.test(raw.trim()) ? n : raw;
  }

  return (
    <div className="space-y-3.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC]/70 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-[13px] font-semibold text-[#1E293B]">
          <SlidersHorizontal className="h-3.5 w-3.5 text-[#0088CA]" />
          Modify Statement Rules
        </div>
        {isModified && (
          <button
            type="button"
            onClick={() => onReset(cid)}
            className="inline-flex items-center gap-1 rounded border border-[#CBD5E1] bg-white px-2 py-0.5 text-[11px] font-medium text-[#475569] hover:border-[#0088CA] hover:text-[#0088CA]"
          >
            <RotateCcw className="h-3 w-3" />
            Reset to Parsed
          </button>
        )}
      </div>

      {/* Category Searchable Dropdown */}
      <div>
        <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
          Category {mode === "admin" ? "(Searchable)" : ""}
        </label>
        <SearchableCombobox
          ariaLabel={`Category for ${cid}`}
          value={effective.category}
          onChange={(val) => onUpdate(cid, { category: val })}
          options={categoryOptions}
          searchPlaceholder="Search category (disease, lab, drug, CPT)..."
          allowCustom={false}
        />
      </div>

      {/* Entity Label / Code Searchable Dropdown */}
      <div>
        <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
          {effective.category === "CONDITION"
            ? "Disease / ICD-10 Code"
            : effective.category === "PROCEDURE"
            ? "Procedure / CPT Code"
            : effective.category === "MEDICATION"
            ? "Medication / GPI Code"
            : effective.category === "LAB"
            ? "Lab Test / LOINC Code"
            : "Entity Label / Clinical Concept"}
        </label>
        <SearchableCombobox
          ariaLabel={`Entity for ${cid}`}
          value={effective.entity}
          onChange={(val) => {
            const match = (VOCAB_BY_CATEGORY[effective.category] ?? []).find(
              (i) => i.label === val
            );
            const patch: Partial<CriterionOverride> = { entity: val };
            if (match?.defaultUnit && !effective.unit) {
              patch.unit = match.defaultUnit;
            }
            onUpdate(cid, patch);
          }}
          options={entityOptions}
          placeholder="Search name or code..."
          searchPlaceholder="Type name or ICD-10 / CPT / GPI / LOINC code..."
          allowCustom
        />
        {activeVocabItem?.code && (
          <div className="mt-1 text-[10.5px] text-[#0369A1]">
            Matched code: <span className="font-mono font-semibold">{activeVocabItem.codeSystem} {activeVocabItem.code}</span>
          </div>
        )}
      </div>

      {/* Quick Dosage Selector for Medications */}
      {effective.category === "MEDICATION" && activeVocabItem?.dosages && (
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
            Quick Dosage Selection
          </label>
          <div className="flex flex-wrap gap-1.5">
            {activeVocabItem.dosages.map((dose) => {
              const isSelected = String(effective.value ?? "") === dose;
              return (
                <button
                  key={dose}
                  type="button"
                  onClick={() => onUpdate(cid, { operator: "EQ", value: dose })}
                  className={`rounded-md border px-2 py-1 text-[11px] font-medium transition-colors ${
                    isSelected
                      ? "border-[#0088CA] bg-[#E0F2FE] text-[#006BA1]"
                      : "border-[#CBD5E1] bg-white text-[#334155] hover:border-[#0088CA]"
                  }`}
                >
                  {dose}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Operator & Value Row */}
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
            Operator
          </label>
          <select
            aria-label={`Operator for ${cid}`}
            value={operator}
            onChange={(e) => {
              const nextOp = e.target.value;
              if (nextOp === "BETWEEN") {
                const start =
                  Array.isArray(effective.value) && effective.value.length === 2
                    ? effective.value
                    : ["", ""];
                onUpdate(cid, { operator: nextOp, value: start });
              } else if (nextOp === "EXISTS" || nextOp === "NOT_EXISTS") {
                onUpdate(cid, { operator: nextOp, value: null });
              } else if (nextOp === "IN") {
                const arr = Array.isArray(effective.value)
                  ? effective.value
                  : effective.value
                  ? [effective.value]
                  : [];
                onUpdate(cid, { operator: nextOp, value: arr });
              } else {
                const single = Array.isArray(effective.value)
                  ? effective.value[0] ?? ""
                  : effective.value ?? "";
                onUpdate(cid, { operator: nextOp, value: single });
              }
            }}
            className="w-full rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
          >
            {OPERATOR_OPTIONS.map((op) => (
              <option key={op.value} value={op.value}>
                {mode === "doctor" ? op.doctorLabel : op.label}
              </option>
            ))}
          </select>
        </div>

        {/* Dynamic Value Control */}
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
            {isBetween ? "Value Range (Min / Max)" : isList ? "Values List" : "Target Value"}
          </label>

          {isPresence ? (
            <div className="rounded-lg border border-dashed border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs italic text-[#64748B]">
              {operator === "EXISTS" ? "Checks presence" : "Checks absence"}
            </div>
          ) : isBetween ? (
            <div className="flex items-center gap-1.5">
              <input
                type="text"
                value={minVal}
                onChange={(e) =>
                  onUpdate(cid, { value: [parseInputVal(e.target.value), parseInputVal(maxVal)] })
                }
                placeholder="Min"
                className="w-full min-w-0 rounded-lg border border-[#CBD5E1] bg-white px-2 py-1.5 text-xs text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
              />
              <span className="text-[11px] text-[#64748B]">to</span>
              <input
                type="text"
                value={maxVal}
                onChange={(e) =>
                  onUpdate(cid, { value: [parseInputVal(minVal), parseInputVal(e.target.value)] })
                }
                placeholder="Max"
                className="w-full min-w-0 rounded-lg border border-[#CBD5E1] bg-white px-2 py-1.5 text-xs text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
              />
            </div>
          ) : isList ? (
            <div className="space-y-1.5">
              <div className="flex gap-1">
                <input
                  type="text"
                  value={listInput}
                  onChange={(e) => setListInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && listInput.trim()) {
                      e.preventDefault();
                      onUpdate(cid, { value: [...listValues, listInput.trim()] });
                      setListInput("");
                    }
                  }}
                  placeholder="Add item + Enter"
                  className="w-full min-w-0 rounded-lg border border-[#CBD5E1] bg-white px-2 py-1.5 text-xs text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => {
                    if (!listInput.trim()) return;
                    onUpdate(cid, { value: [...listValues, listInput.trim()] });
                    setListInput("");
                  }}
                  className="inline-flex shrink-0 items-center rounded-lg border border-[#CBD5E1] bg-white px-2 text-[#475569] hover:border-[#0088CA] hover:text-[#0088CA]"
                >
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>
              {listValues.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {listValues.map((v, i) => (
                    <span
                      key={`${v}-${i}`}
                      className="inline-flex items-center gap-1 rounded bg-[#E0F2FE] px-1.5 py-0.5 text-[10.5px] font-medium text-[#0369A1]"
                    >
                      {v}
                      <button
                        type="button"
                        onClick={() =>
                          onUpdate(cid, { value: listValues.filter((_, idx) => idx !== i) })
                        }
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <input
              type="text"
              value={effective.value === null || effective.value === undefined ? "" : String(effective.value)}
              onChange={(e) => onUpdate(cid, { value: parseInputVal(e.target.value) })}
              placeholder="e.g. 7.5 or Class III"
              className="w-full rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs text-[#1E293B] focus:border-[#0088CA] focus:outline-none"
            />
          )}
        </div>
      </div>

      {/* Unit & Timeframe Row */}
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
            Unit / Dosage Unit
          </label>
          <SearchableCombobox
            ariaLabel={`Unit for ${cid}`}
            value={effective.unit ?? ""}
            onChange={(val) => onUpdate(cid, { unit: val || null })}
            options={unitOptions}
            placeholder="e.g. %, mg, mg/dL"
            searchPlaceholder="Search unit..."
            allowCustom
          />
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-[#475569]">
            Timeframe
          </label>
          <SearchableCombobox
            ariaLabel={`Timeframe for ${cid}`}
            value={effective.timeframe ?? ""}
            onChange={(val) => onUpdate(cid, { timeframe: val || null })}
            options={timeframeOptions}
            placeholder="e.g. Within 6 months"
            searchPlaceholder="Search timeframe..."
            allowCustom
          />
        </div>
      </div>

      {/* Routing / Record Source Mapping */}
      <div className="border-t border-[#E2E8F0] pt-3">
        <label className="mb-1.5 block text-[11px] font-semibold text-[#475569]">
          {mode === "doctor" ? "Record Source Mapping" : "Routing Classification"}
        </label>
        <div className="grid grid-cols-1 gap-1.5">
          {DOCTOR_MAPPING_OPTIONS.map((opt) => {
            const isSelected = effectiveTag === opt.tag;
            const isDefault = classified.routing_tag === opt.tag;
            return (
              <button
                key={opt.tag}
                type="button"
                onClick={() => onUpdate(cid, { routing_tag: opt.tag })}
                className={`flex items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left transition-colors ${
                  isSelected
                    ? "border-[#0088CA] bg-[#F0F9FF]"
                    : "border-[#E2E8F0] bg-white hover:bg-[#F8FAFC]"
                }`}
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5 text-xs font-semibold text-[#1E293B]">
                    <span>{mode === "doctor" ? opt.label : opt.tag}</span>
                    {isDefault && (
                      <span className="rounded bg-[#F1F5F9] px-1.5 py-0.5 text-[9.5px] font-medium text-[#64748B]">
                        Auto
                      </span>
                    )}
                  </div>
                  <div className="text-[10.5px] text-[#5C6B73]">
                    {mode === "doctor" ? opt.description : getDoctorMappingLabel(opt.tag)}
                  </div>
                </div>
                <span
                  className={`flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full border ${
                    isSelected ? "border-[#0088CA] bg-[#0088CA]" : "border-[#CBD5E1]"
                  }`}
                >
                  {isSelected && <span className="h-1.5 w-1.5 rounded-full bg-white" />}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Diff Hint vs Original Parsed Criterion */}
      {isModified && (
        <div className="rounded-lg border border-[#FCD34D] bg-[#FFFBEB] px-3 py-2 text-[11px] text-[#92400E]">
          <strong>Original parsed:</strong> {classified.criterion.category} ·{" "}
          {classified.criterion.entity} · {classified.criterion.operator}{" "}
          {Array.isArray(classified.criterion.value)
            ? classified.criterion.value.join("–")
            : classified.criterion.value ?? ""}{" "}
          {classified.criterion.unit ?? ""} (
          {mode === "doctor"
            ? getDoctorMappingLabel(classified.routing_tag)
            : classified.routing_tag}
          )
        </div>
      )}
    </div>
  );
}
