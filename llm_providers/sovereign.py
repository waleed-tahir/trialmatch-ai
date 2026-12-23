"""Sovereign / Self-hosted local LLM & embedding providers (zero cloud egress)."""

from __future__ import annotations

from typing import List

import httpx

from core.config import Settings
from llm_providers.base import EmbeddingProvider, LLMProvider


class OllamaLLMProvider(LLMProvider):
    provider_name = "ollama"
    is_cloud = False

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_llm_model

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            return str(resp.json()["message"]["content"])


class OpenAICompatibleLocalLLMProvider(LLMProvider):
    """Works with self-hosted vLLM, TGI, LM Studio, or llama.cpp OpenAI-compatible servers."""

    provider_name = "openai_compatible_local"
    is_cloud = False

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.local_openai_base_url.rstrip("/")
        self.model = settings.local_openai_model

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload)
            resp.raise_for_status()
            return str(resp.json()["choices"][0]["message"]["content"])


class OllamaEmbeddingProvider(EmbeddingProvider):
    provider_name = "ollama"
    is_cloud = False

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_embedding_model
        self.dimension = settings.embedding_dim

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        with httpx.Client(timeout=60.0) as client:
            for text in texts:
                resp = client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                )
                resp.raise_for_status()
                vectors.append(list(resp.json()["embedding"]))
        return vectors


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    provider_name = "sentence_transformers"
    is_cloud = False

    def __init__(self, settings: Settings) -> None:
        from sentence_transformers import SentenceTransformer  # type: ignore

        self._model = SentenceTransformer(settings.sentence_transformers_model)
        self.dimension = int(self._model.get_sentence_embedding_dimension())

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return [vec.tolist() for vec in embeddings]
