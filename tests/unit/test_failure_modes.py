"""TM-13: Failure-mode tests ensuring controlled outcomes (never false MATCH)."""

import json

import pytest

from core.models import CriterionStatus, DocumentChunk, ExplanationVerificationStatus
from criteria_parser.criteria_parser import CriteriaParser
from llm_providers.base import LLMProvider
from rag_milvus.store import ClinicalVectorStore
from rag_milvus.verifier import UnstructuredRAGVerifier


class _AlwaysBadJSONLLM(LLMProvider):
    provider_name = "bad_json"

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 2048) -> str:
        return "not valid json {{"


class _InvalidEnumLLM(LLMProvider):
    provider_name = "invalid_enum"

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 2048) -> str:
        return json.dumps({"status": "MAYBE_PROBABLY", "confidence": 0.9, "reasoning": "unsure", "quoted_snippets": []})


class _FabricatedQuoteLLM(LLMProvider):
    provider_name = "fabricated_quote"

    def generate(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 2048) -> str:
        return json.dumps(
            {
                "status": "MATCH",
                "confidence": 0.95,
                "reasoning": "Patient has severe heart failure.",
                "quoted_snippets": [
                    {"doc_id": "DOC-1001-A", "doc_type": "clinical_note", "doc_date": "2026-11-18", "excerpt": "COMPLETELY FABRICATED QUOTE NOT IN CHUNK"}
                ],
            }
        )


class _FailingVectorStore(ClinicalVectorStore):
    def upsert_chunks(self, chunks):
        return 0

    def search_patient_chunks(self, patient_id, query_text, top_k=4):
        raise RuntimeError("Milvus connection timed out")


class _SingleChunkStore(ClinicalVectorStore):
    def upsert_chunks(self, chunks):
        return 0

    def search_patient_chunks(self, patient_id, query_text, top_k=4):
        return [
            DocumentChunk(
                chunk_id="C1",
                patient_id="PT-1001",
                doc_id="DOC-1001-A",
                doc_type="clinical_note",
                doc_date="2026-11-18",
                chunk_text="Endocrinology note: No history of heart failure. HbA1c 8.4%.",
                score=0.9,
            )
        ]


def test_malformed_llm_json_raises_explicit_error_after_retries():
    parser = CriteriaParser(llm_provider=_AlwaysBadJSONLLM(), max_retries=1)
    with pytest.raises(ValueError, match="Failed to parse"):
        parser.parse("NCT05123456", "Inclusion Criteria:\n- Age >= 18")


def test_invalid_llm_enum_returns_insufficient_data():
    verifier = UnstructuredRAGVerifier(vector_store=_SingleChunkStore(), llm_provider=_InvalidEnumLLM())
    ev = verifier.verify("PT-1001", "Patient has heart failure.")
    assert ev.status == CriterionStatus.INSUFFICIENT_DATA
    assert ev.confidence == 0.0


def test_retrieval_failure_propagates_cleanly():
    verifier = UnstructuredRAGVerifier(vector_store=_FailingVectorStore(), llm_provider=_InvalidEnumLLM())
    with pytest.raises(RuntimeError, match="Milvus connection timed out"):
        verifier.verify("PT-1001", "Patient has heart failure.")


def test_fabricated_quote_flagged_unverified_and_confidence_downgraded():
    verifier = UnstructuredRAGVerifier(vector_store=_SingleChunkStore(), llm_provider=_FabricatedQuoteLLM())
    ev = verifier.verify("PT-1001", "Patient has heart failure.")
    assert ev.verification_status == ExplanationVerificationStatus.UNVERIFIED
    assert len(ev.unverified_quotes) == 1
    assert ev.confidence <= 0.25
    assert "[UNVERIFIED QUOTE]" in ev.reasoning
