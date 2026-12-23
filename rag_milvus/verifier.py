"""LLM verification over patient-scoped Milvus RAG chunks with quote grounding (TM-05, TM-12)."""

from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from core.models import (
    CriterionStatus,
    DocumentChunk,
    EvidenceProvenance,
    EvidenceState,
    ExplanationVerificationStatus,
    UnstructuredEvidence,
    UnstructuredVerification,
)
from llm_providers.base import LLMProvider
from prompts.registry import PromptAdapter, get_prompt_adapter
from rag_milvus.store import ClinicalVectorStore


def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def verify_quoted_snippets(
    snippets: List[Dict[str, str]],
    chunks: List[DocumentChunk],
) -> Tuple[ExplanationVerificationStatus, List[Dict[str, str]], List[str]]:
    """Deterministically verify quoted excerpts appear verbatim in retrieved chunks (TM-12)."""
    if not snippets:
        return ExplanationVerificationStatus.UNVERIFIED, [], []

    chunk_map = {c.doc_id: _normalize_ws(c.chunk_text) for c in chunks}
    verified: List[Dict[str, str]] = []
    unverified: List[str] = []

    for sn in snippets:
        did = sn.get("doc_id", "")
        excerpt = sn.get("excerpt", "")
        norm_exc = _normalize_ws(excerpt)
        source_text = chunk_map.get(did, "")
        if did in chunk_map and norm_exc and norm_exc in source_text:
            verified.append(sn)
        else:
            unverified.append(f"[{did or 'unknown'}] {excerpt[:120]}")

    if verified and not unverified:
        return ExplanationVerificationStatus.VERIFIED, verified, unverified
    if verified and unverified:
        return ExplanationVerificationStatus.PARTIAL, verified, unverified
    return ExplanationVerificationStatus.UNVERIFIED, verified, unverified


class UnstructuredRAGVerifier:
    """Retrieves strictly patient-scoped chunks from Milvus and verifies with LLM."""

    def __init__(
        self,
        vector_store: ClinicalVectorStore,
        llm_provider: LLMProvider,
        prompt_adapter: Optional[PromptAdapter] = None,
        top_k: int = 4,
    ) -> None:
        self.vector_store = vector_store
        self.llm = llm_provider
        self.prompts = prompt_adapter or get_prompt_adapter("default")
        self.top_k = top_k

    def verify(self, patient_id: str, serialized_nlp: str) -> UnstructuredEvidence:
        chunks = self.vector_store.search_patient_chunks(
            patient_id=patient_id,
            query_text=serialized_nlp,
            top_k=self.top_k,
        )

        if not chunks:
            return UnstructuredEvidence(
                serialized_nlp=serialized_nlp,
                status=CriterionStatus.INSUFFICIENT_DATA,
                evidence_state=EvidenceState.INSUFFICIENT,
                confidence=0.1,
                reasoning="No clinical document excerpts found for this patient in Milvus.",
                verification_status=ExplanationVerificationStatus.UNVERIFIED,
                retrieved_chunks=[],
                quoted_snippets=[],
                provenance=[],
            )

        rendered = self.prompts.render(
            "verify_unstructured",
            {
                "statement": serialized_nlp,
                "chunks": chunks,
            },
        )
        raw = self.llm.generate(
            system_prompt=rendered.system_prompt,
            user_prompt=rendered.user_prompt,
            temperature=0.0,
        )

        try:
            parsed = UnstructuredVerification.model_validate(json.loads(_strip_json_fences(raw)))
        except Exception as exc:
            return UnstructuredEvidence(
                serialized_nlp=serialized_nlp,
                status=CriterionStatus.INSUFFICIENT_DATA,
                evidence_state=EvidenceState.INSUFFICIENT,
                confidence=0.0,
                reasoning=f"Unable to parse structured verification output from LLM: {exc}",
                verification_status=ExplanationVerificationStatus.UNVERIFIED,
                retrieved_chunks=chunks,
                quoted_snippets=[],
                provenance=[],
            )

        ev_state = {
            CriterionStatus.MATCH: EvidenceState.POSITIVE,
            CriterionStatus.NO_MATCH: EvidenceState.NEGATIVE,
            CriterionStatus.CONFLICT: EvidenceState.CONTRADICTORY,
            CriterionStatus.INSUFFICIENT_DATA: EvidenceState.INSUFFICIENT,
        }.get(parsed.status, EvidenceState.INSUFFICIENT)

        # TM-12: Verify quoted snippets BEFORE attaching them to provenance or evidence
        v_status, verified_snippets, unverified_quotes = verify_quoted_snippets(
            parsed.quoted_snippets, chunks
        )

        eff_conf = parsed.confidence
        eff_reasoning = parsed.reasoning
        if parsed.quoted_snippets and v_status == ExplanationVerificationStatus.UNVERIFIED:
            eff_conf = min(eff_conf, 0.25)
            eff_reasoning = f"[UNVERIFIED QUOTE] {parsed.reasoning}"

        chunk_by_doc = {c.doc_id: c for c in chunks}
        provenance: List[EvidenceProvenance] = []
        for sn in verified_snippets:
            did = sn.get("doc_id", "")
            matched_chunk = chunk_by_doc.get(did)
            provenance.append(
                EvidenceProvenance(
                    source_system="milvus_rag",
                    source_id=did or "unknown_doc",
                    record_date=sn.get("doc_date") or (matched_chunk.doc_date if matched_chunk else None),
                    excerpt=sn.get("excerpt", ""),
                    retrieval_score=matched_chunk.score if matched_chunk else None,
                )
            )
        # Fallback provenance points to actual top retrieved chunk (never fabricated text)
        if not provenance and chunks:
            top = chunks[0]
            provenance.append(
                EvidenceProvenance(
                    source_system="milvus_rag",
                    source_id=top.doc_id,
                    record_date=top.doc_date,
                    excerpt=top.chunk_text[:220],
                    retrieval_score=top.score,
                )
            )

        return UnstructuredEvidence(
            serialized_nlp=serialized_nlp,
            status=parsed.status,
            evidence_state=ev_state,
            confidence=eff_conf,
            reasoning=eff_reasoning,
            verification_status=v_status,
            unverified_quotes=unverified_quotes,
            retrieved_chunks=chunks,
            quoted_snippets=verified_snippets,
            provenance=provenance,
        )
