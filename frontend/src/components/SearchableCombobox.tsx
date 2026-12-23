import { useEffect, useMemo, useRef, useState } from "react";
import { Check, ChevronDown, Search, X } from "lucide-react";

export interface ComboboxOption {
  value: string;
  label: string;
  badge?: string;
  sublabel?: string;
}

interface SearchableComboboxProps {
  value: string;
  onChange: (value: string, option?: ComboboxOption) => void;
  options: ComboboxOption[];
  placeholder?: string;
  searchPlaceholder?: string;
  allowCustom?: boolean;
  emptyText?: string;
  ariaLabel?: string;
  className?: string;
}

export function SearchableCombobox({
  value,
  onChange,
  options,
  placeholder = "Select or search...",
  searchPlaceholder = "Type name or code (ICD, CPT, GPI, LOINC)...",
  allowCustom = true,
  emptyText = "No matching entries found",
  ariaLabel,
  className = "",
}: SearchableComboboxProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  useEffect(() => {
    if (open) {
      setTimeout(() => inputRef.current?.focus(), 20);
    } else {
      setQuery("");
    }
  }, [open]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter(
      (opt) =>
        opt.label.toLowerCase().includes(q) ||
        opt.value.toLowerCase().includes(q) ||
        (opt.badge ?? "").toLowerCase().includes(q) ||
        (opt.sublabel ?? "").toLowerCase().includes(q)
    );
  }, [options, query]);

  const exactExists = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return options.some(
      (o) => o.value.toLowerCase() === q || o.label.toLowerCase() === q
    );
  }, [options, query]);

  const selectedOption = options.find((o) => o.value === value);

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <button
        type="button"
        aria-label={ariaLabel}
        onClick={() => setOpen((o) => !o)}
        className={`flex w-full items-center justify-between gap-2 rounded-lg border bg-white px-2.5 py-1.5 text-left text-xs transition-colors ${
          open
            ? "border-[#0088CA] ring-2 ring-[#0088CA]/15"
            : "border-[#CBD5E1] hover:border-[#94A3B8]"
        }`}
      >
        <div className="flex min-w-0 flex-1 items-center gap-1.5">
          {selectedOption?.badge && (
            <span className="shrink-0 rounded bg-[#E0F2FE] px-1.5 py-0.5 font-mono text-[9.5px] font-semibold text-[#0369A1]">
              {selectedOption.badge}
            </span>
          )}
          <span
            className={`truncate ${
              value ? "font-medium text-[#1E293B]" : "text-[#94A3B8]"
            }`}
          >
            {selectedOption?.label || value || placeholder}
          </span>
        </div>
        <ChevronDown className="h-3.5 w-3.5 shrink-0 text-[#64748B]" />
      </button>

      {open && (
        <div className="absolute left-0 right-0 top-[calc(100%+4px)] z-50 min-w-[240px] rounded-xl border border-[#CBD5E1] bg-white shadow-xl">
          {/* Search Input */}
          <div className="flex items-center gap-2 border-b border-[#E2E8F0] px-2.5 py-2">
            <Search className="h-3.5 w-3.5 shrink-0 text-[#64748B]" />
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Escape") {
                  setOpen(false);
                } else if (e.key === "Enter") {
                  e.preventDefault();
                  if (filtered.length > 0) {
                    onChange(filtered[0].value, filtered[0]);
                    setOpen(false);
                  } else if (allowCustom && query.trim()) {
                    onChange(query.trim());
                    setOpen(false);
                  }
                }
              }}
              placeholder={searchPlaceholder}
              className="w-full bg-transparent text-xs text-[#1E293B] placeholder:text-[#94A3B8] focus:outline-none"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                className="text-[#94A3B8] hover:text-[#475569]"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          {/* Options List */}
          <div className="max-h-60 overflow-y-auto p-1">
            {allowCustom && query.trim() && !exactExists && (
              <button
                type="button"
                onClick={() => {
                  onChange(query.trim());
                  setOpen(false);
                }}
                className="mb-1 flex w-full items-center gap-2 rounded-lg border border-dashed border-[#0088CA] bg-[#F0F9FF] px-2.5 py-2 text-left text-xs font-medium text-[#006BA1] hover:bg-[#E0F2FE]"
              >
                <span>Use custom value: &ldquo;{query.trim()}&rdquo;</span>
              </button>
            )}

            {filtered.length === 0 ? (
              <div className="px-3 py-4 text-center text-xs text-[#64748B]">
                {emptyText}
              </div>
            ) : (
              filtered.map((opt) => {
                const isSelected = opt.value === value;
                return (
                  <button
                    key={`${opt.badge ?? ""}-${opt.value}`}
                    type="button"
                    onClick={() => {
                      onChange(opt.value, opt);
                      setOpen(false);
                    }}
                    className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition-colors ${
                      isSelected
                        ? "bg-[#F0F9FF] text-[#006BA1]"
                        : "text-[#1E293B] hover:bg-[#F8FAFC]"
                    }`}
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {opt.badge && (
                          <span className="shrink-0 rounded bg-[#F1F5F9] px-1.5 py-0.5 font-mono text-[9.5px] font-semibold text-[#475569]">
                            {opt.badge}
                          </span>
                        )}
                        <span className="truncate font-medium">{opt.label}</span>
                      </div>
                      {opt.sublabel && (
                        <div className="mt-0.5 truncate text-[10.5px] text-[#64748B]">
                          {opt.sublabel}
                        </div>
                      )}
                    </div>
                    {isSelected && <Check className="h-3.5 w-3.5 shrink-0 text-[#0088CA]" />}
                  </button>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
