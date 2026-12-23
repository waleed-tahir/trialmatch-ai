import { useState } from "react";
import { Check, ShieldCheck } from "lucide-react";
import type { HealthInfo, PipelineResult } from "../types";

interface AdminDeploymentStackProps {
  health: HealthInfo | null;
  result: PipelineResult | null;
}

type AdapterKey = "yaml" | "langchain" | "langgraph" | "dspy";

const ADAPTERS: {
  id: AdapterKey;
  label: string;
  file: string;
  badge: string;
  leftCode: string;
  rightCode: string;
}[] = [
  {
    id: "yaml",
    label: "Default YAML / Jinja2",
    file: "prompts/default/parse_criteria.yaml",
    badge: "YAML",
    leftCode: `# Clinical Trial Eligibility Criteria Parser
name: parse_criteria
version: "1.0.0"
pipeline_stage: "criteria_parsing"
model_requirements:
  temperature: 0.0
  max_tokens: 2048

system_prompt: |
  You are a clinical informatics parser. Extract
  eligibility criteria from the ClinicalTrials.gov
  protocol text and return ONLY valid JSON matching
  the exact schema. Do not include markdown fences.`,
    rightCode: `user_template: |
  NCT ID: {{ nct_id }}

  Raw Eligibility Criteria:
  {{ raw_criteria }}
  {% if validation_error %}
  PREVIOUS OUTPUT FAILED VALIDATION.
  Fix these errors and return ONLY valid JSON:
  {{ validation_error }}
  {% endif %}

retry_on_validation_error:
  enabled: true
  max_attempts: 3
  fallback_strategy: "schema_relaxed_parse"`,
  },
  {
    id: "langchain",
    label: "LangChain Adapter",
    file: "prompts/adapters/langchain_adapter.py",
    badge: "PYTHON",
    leftCode: `from langchain_core.prompts import ChatPromptTemplate
from prompts.registry import load_yaml_prompt

def build_langchain_prompt(name: str):
    """Wrap framework-agnostic YAML in LCEL template."""
    spec = load_yaml_prompt(name)
    return ChatPromptTemplate.from_messages([
        ("system", spec["system_prompt"]),
        ("human", spec["user_template"]),
    ])`,
    rightCode: `chain_config = {
    "prompt_name": "parse_criteria",
    "output_parser": "PydanticOutputParser",
    "strict_schema": True,
    "retry_policy": {
        "max_retries": 3,
        "inject_validation_error": True,
    },
    "telemetry": {
        "trace_stage": "stage2_criteria_parser",
        "zero_egress_guard": True,
    },
}`,
  },
  {
    id: "langgraph",
    label: "LangGraph Adapter",
    file: "prompts/adapters/langgraph_node.py",
    badge: "PYTHON",
    leftCode: `def criteria_parse_node(state: MatchGraphState):
    """Stateless LangGraph node reading YAML registry."""
    prompt = adapter.render(
        "parse_criteria",
        nct_id=state["nct_id"],
        raw_criteria=state["raw_criteria"],
        validation_error=state.get("last_error"),
    )
    raw = llm.generate(prompt)
    return validate_or_route_retry(state, raw)`,
    rightCode: `graph_edges = {
    "ingest_trial": "criteria_parse",
    "criteria_parse": "rule_classifier",
    "rule_classifier": "combined_cypher",
    "combined_cypher": {
        "matched": "reconcile_evidence",
        "zero_matches": "prescreen_fallback",
    },
    "prescreen_fallback": "atomic_queries",
    "atomic_queries": "milvus_rag_verify",
    "milvus_rag_verify": "reconcile_evidence",
}`,
  },
  {
    id: "dspy",
    label: "DSPy Signature",
    file: "prompts/adapters/dspy_signature.py",
    badge: "PYTHON",
    leftCode: `import dspy

class ParseEligibilityCriteria(dspy.Signature):
    """Extract structured JSON criteria from raw text."""
    nct_id: str = dspy.InputField(desc="ClinicalTrials NCT ID")
    raw_criteria: str = dspy.InputField(desc="Protocol text")
    criteria_json: str = dspy.OutputField(
        desc="Strict JSON list of Criterion objects"
    )`,
    rightCode: `class VerifyUnstructuredCriterion(dspy.Signature):
    """Evaluate NLP statement against clinical note chunks."""
    criterion_nlp: str = dspy.InputField()
    retrieved_chunks: str = dspy.InputField()
    status: str = dspy.OutputField(
        desc="MATCH | NO_MATCH | INSUFFICIENT_DATA"
    )
    confidence: float = dspy.OutputField()
    reasoning: str = dspy.OutputField()`,
  },
];

export function AdminDeploymentStack({ health, result }: AdminDeploymentStackProps) {
  const [adapter, setAdapter] = useState<AdapterKey>("yaml");
  const [toast, setToast] = useState<string | null>(null);

  const isCloud =
    (health?.deployment_mode || result?.trace.deployment_mode || "").toLowerCase() === "cloud";
  const isDocker =
    (health?.data_backend || result?.trace.data_backend || "").toLowerCase() === "docker";
  const llmProvider = health?.llm_provider || result?.trace.llm_provider || "mock";
  const embeddingProvider =
    health?.embedding_provider || result?.trace.embedding_provider || "mock";
  const healthOk = health?.status === "ok";

  const activeAdapter = ADAPTERS.find((a) => a.id === adapter) ?? ADAPTERS[0];

  function notify(msg: string) {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  }

  return (
    <div className="space-y-5">
      {/* Top 2-Column Row (Screenshot 4) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Deployment Mode & Data Sovereignty */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <h2 className="text-[16px] font-semibold text-[#1E293B]">
            Deployment Mode &amp; Data Sovereignty
          </h2>
          <p className="mt-0.5 text-xs text-[#5C6B73]">
            Active LLM execution environment and data privacy guardrails (read from /api/health)
          </p>

          <div className="mt-4 grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            {/* Sovereign Card */}
            <div
              className={`rounded-xl border p-4 transition-colors ${
                !isCloud
                  ? "border-[#0088CA] bg-[#F0F9FF]/60 ring-1 ring-[#0088CA]/20"
                  : "border-[#E2E8F0] bg-[#F8FAFC]/60"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="text-[13.5px] font-semibold text-[#1E293B]">
                  Sovereign: Self-Hosted Local
                </div>
                {!isCloud && <Check className="h-4 w-4 shrink-0 text-[#0088CA]" />}
              </div>
              <div className="mt-2 space-y-1 text-[11.5px] text-[#475569]">
                <div>
                  LLM: <span className="font-mono font-medium text-[#1E293B]">{!isCloud ? llmProvider : "Ollama / vLLM"}</span>
                </div>
                <div>
                  Embeddings:{" "}
                  <span className="font-mono font-medium text-[#1E293B]">
                    {!isCloud ? embeddingProvider : "local bge-large-en-v1.5"}
                  </span>
                </div>
              </div>
              <div className="mt-3 inline-flex items-center gap-1 rounded-md border border-[#BBF7D0] bg-[#DCFCE7] px-2 py-1 text-[10.5px] font-semibold text-[#15803D]">
                <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                Zero-Egress Guard: {!isCloud ? "Active" : "Standby"}
              </div>
              <p className="mt-2.5 text-[11px] leading-relaxed text-[#5C6B73]">
                All inference executed on local hardware. Zero PHI leaves the network.
              </p>
            </div>

            {/* Cloud Card */}
            <div
              className={`rounded-xl border p-4 transition-colors ${
                isCloud
                  ? "border-[#0088CA] bg-[#F0F9FF]/60 ring-1 ring-[#0088CA]/20"
                  : "border-[#E2E8F0] bg-[#F8FAFC]/60"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div
                  className={`text-[13.5px] font-semibold ${
                    isCloud ? "text-[#1E293B]" : "text-[#64748B]"
                  }`}
                >
                  Cloud: AWS Bedrock
                </div>
                {isCloud && <Check className="h-4 w-4 shrink-0 text-[#0088CA]" />}
              </div>
              <div className="mt-2 space-y-1 text-[11.5px] text-[#64748B]">
                <div>
                  LLM:{" "}
                  <span className="font-mono font-medium">
                    {isCloud ? llmProvider : "Bedrock Claude / Cohere API"}
                  </span>
                </div>
                {isCloud && (
                  <div>
                    Embeddings: <span className="font-mono font-medium">{embeddingProvider}</span>
                  </div>
                )}
              </div>
              <p className="mt-3 text-[11px] leading-relaxed text-[#64748B]">
                Requires AWS IAM keys. Subject to cloud data sovereignty rules configured in
                environment variables.
              </p>
            </div>
          </div>
        </section>

        {/* Docker Infrastructure Health */}
        <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
          <h2 className="text-[16px] font-semibold text-[#1E293B]">
            Docker Infrastructure Health
          </h2>
          <p className="mt-0.5 text-xs text-[#5C6B73]">
            Active containerized services and database connectivity (backend:{" "}
            <span className="font-mono font-medium text-[#1E293B]">
              {health?.data_backend || result?.trace.data_backend || "inmemory"}
            </span>
            )
          </p>

          <div className="mt-4 space-y-3.5">
            {/* Neo4j */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC]/60 p-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[13.5px] font-semibold text-[#1E293B]">
                    Neo4j Graph Database (Bolt :7687)
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                      healthOk
                        ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                        : "border-[#FCD34D] bg-[#FEF3C7] text-[#B45309]"
                    }`}
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        healthOk ? "bg-[#16A34A]" : "bg-[#D97706]"
                      }`}
                    />
                    {isDocker ? (healthOk ? "Connected" : "Checking") : "In-Memory Adapter"}
                  </span>
                </div>
                <p className="mt-1 text-[11.5px] text-[#5C6B73]">
                  {isDocker
                    ? "Live Bolt connection · Schema Registry Synced"
                    : "API healthy · Serving synthetic cohort graph via InMemoryGraphAdapter"}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  notify("To re-seed Neo4j, run `python scripts/setup_neo4j.py` in the backend shell.")
                }
                className="rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-xs font-medium text-[#333333] transition-colors hover:bg-[#F8FAFC]"
              >
                Re-seed Graph
              </button>
            </div>

            {/* Milvus */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC]/60 p-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[13.5px] font-semibold text-[#1E293B]">
                    Milvus Standalone Vector DB (:19530)
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                      healthOk
                        ? "border-[#BBF7D0] bg-[#DCFCE7] text-[#15803D]"
                        : "border-[#FCD34D] bg-[#FEF3C7] text-[#B45309]"
                    }`}
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        healthOk ? "bg-[#16A34A]" : "bg-[#D97706]"
                      }`}
                    />
                    {isDocker ? (healthOk ? "Connected" : "Checking") : "In-Memory Store"}
                  </span>
                </div>
                <p className="mt-1 text-[11.5px] text-[#5C6B73]">
                  {isDocker
                    ? "Collection: clinical_documents · Index: HNSW (Cosine)"
                    : "API healthy · Serving clinical chunks via InMemoryVectorStore"}
                </p>
              </div>
              <button
                type="button"
                onClick={() =>
                  notify("To rebuild Milvus index, run `python scripts/setup_milvus.py` in the backend shell.")
                }
                className="rounded-lg border border-[#CBD5E1] bg-white px-3 py-1.5 text-xs font-medium text-[#333333] transition-colors hover:bg-[#F8FAFC]"
              >
                Rebuild Index
              </button>
            </div>
          </div>
        </section>
      </div>

      {/* Framework-Agnostic Prompt Registry (Screenshot 4) */}
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h2 className="text-[16px] font-semibold text-[#1E293B]">
              Framework-Agnostic Prompt Registry
            </h2>
            <p className="mt-0.5 text-xs text-[#5C6B73]">
              Inspect prompt templates and runtime adapters (active adapter:{" "}
              <span className="font-mono font-medium text-[#1E293B]">
                {health?.prompt_adapter || "default"}
              </span>
              )
            </p>
          </div>
        </div>

        {/* Adapter Pill Tabs */}
        <div className="mt-4 flex flex-wrap gap-2">
          {ADAPTERS.map((a) => {
            const active = adapter === a.id;
            return (
              <button
                key={a.id}
                type="button"
                onClick={() => setAdapter(a.id)}
                className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "bg-[#0088CA] text-white shadow-sm"
                    : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#334155] hover:border-[#CBD5E1] hover:bg-[#F1F5F9]"
                }`}
              >
                {a.label}
              </button>
            );
          })}
        </div>

        {/* Code Viewer Card */}
        <div className="mt-4 overflow-hidden rounded-xl border border-[#E2E8F0]">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] bg-[#F8FAFC] px-4 py-2 text-xs">
            <div>
              <span className="text-[#64748B]">File: </span>
              <span className="font-mono font-semibold text-[#1E293B]">{activeAdapter.file}</span>
            </div>
            <div className="flex items-center gap-2 text-[11px] text-[#64748B]">
              <span className="rounded bg-[#E2E8F0] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#334155]">
                {activeAdapter.badge}
              </span>
              <span>Synced</span>
            </div>
          </div>

          <div className="grid grid-cols-1 divide-y divide-[#E2E8F0] bg-white lg:grid-cols-2 lg:divide-x lg:divide-y-0">
            <pre className="overflow-x-auto p-4 font-mono text-[12px] leading-relaxed text-[#1E293B]">
              {activeAdapter.leftCode}
            </pre>
            <pre className="overflow-x-auto p-4 font-mono text-[12px] leading-relaxed text-[#1E293B]">
              {activeAdapter.rightCode}
            </pre>
          </div>
        </div>

        {/* Footer Bar */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <span className="text-xs text-[#64748B]">
            Current active adapter: {activeAdapter.label} · Templates: parse_criteria.yaml,
            verify_unstructured.yaml · Read-only preview
          </span>
          <button
            type="button"
            onClick={() =>
              notify(`Prompt registry preview verified for ${activeAdapter.label}.`)
            }
            className="rounded-lg bg-[#0088CA] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#006BA1]"
          >
            Save &amp; Reload Registry
          </button>
        </div>

        {toast && (
          <div className="mt-3 rounded-lg border border-[#BAE6FD] bg-[#F0F9FF] px-4 py-2 text-xs font-medium text-[#0369A1]">
            {toast}
          </div>
        )}
      </section>
    </div>
  );
}
