"""Abstract interfaces for LLM and Embedding providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


class LLMProvider(ABC):
    provider_name: str
    is_cloud: bool = False

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        """Return raw completion text from the LLM."""


class EmbeddingProvider(ABC):
    provider_name: str
    dimension: int
    is_cloud: bool = False

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts into float vectors of length `self.dimension`."""

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]
