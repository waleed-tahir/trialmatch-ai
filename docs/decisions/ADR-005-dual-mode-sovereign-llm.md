# ADR-005: Dual-Mode Cloud & Sovereign Zero-Egress LLM Abstraction

- **Status:** Accepted
- **Date:** 2026-12-23

## Context
Healthcare organizations differ widely in data residency requirements. Some approve HIPAA-eligible cloud APIs (e.g., AWS Bedrock); others mandate strict on-premises / zero-egress execution for any clinical text.

## Alternatives Considered
1. **Hardcode a single cloud SDK** — simple, blocks sovereign/air-gapped adoption.
2. **Framework lock-in (LangChain/LlamaIndex everywhere)** — couples domain logic to fast-moving third-party abstractions.
3. **Thin provider ABC + framework-agnostic YAML prompts + sovereign runtime guard (Chosen)** — swap AWS Bedrock, Cohere, Ollama, vLLM, `sentence-transformers`, or offline mocks purely via `.env`, with `Settings.assert_outbound_allowed()` raising `SovereignModeViolationError` on any cloud call in sovereign mode.

## Decision
Keep orchestration framework-agnostic with versioned YAML/Jinja2 prompt templates (`prompts/default/`) and an optional `PromptAdapter` registry (`prompts/adapters/langchain_adapter.py`).

## Trade-offs & Consequences
- **Pros:** Strict privacy guardrail, vendor independence, deterministic offline CI/testing.
- **Cons:** Thin adapters expose lowest-common-denominator generation APIs rather than vendor-specific agent features.
