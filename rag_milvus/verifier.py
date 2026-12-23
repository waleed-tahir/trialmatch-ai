"""LLM verification over patient-scoped Milvus RAG chunks."""

from __future__ import annotations

import json
import re
from typing import Optional

from core.models import (
    CriterionStatus,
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
                confidence=0.1,
                reasoning="No clinical document excerpts found for this patient in Milvus.",
                retrieved_chunks=[],
                quoted_snippets=[],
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
                confidence=0.0,
                reasoning=f"Unable to parse structured verification output from LLM: {exc}",
                retrieved_chunks=chunks,
                quoted_snippets=[],
            )

        return UnstructuredEvidence(
            serialized_nlp=serialized_nlp,
            status=parsed.status,
            confidence=parsed.confidence,
            reasoning=parsed.reasoning,
            retrieved_chunks=chunks,
            quoted_snippets=parsed.quoted_snippets,
        )
