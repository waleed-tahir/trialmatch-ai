"""Factory functions selecting Cloud or Sovereign providers from configuration."""

from __future__ import annotations

from core.config import Settings, get_settings
from llm_providers.base import EmbeddingProvider, LLMProvider
from llm_providers.mock import MockEmbeddingProvider, MockLLMProvider


def get_llm_provider(settings: Settings = None) -> LLMProvider:  # type: ignore[assignment]
    cfg = settings or get_settings()
    cfg.validate_provider_policy()
    name = cfg.llm_provider.lower()

    if name == "mock":
        return MockLLMProvider()
    if name == "bedrock":
        from llm_providers.cloud import AWSBedrockLLMProvider

        return AWSBedrockLLMProvider(cfg)
    if name == "cohere":
        from llm_providers.cloud import CohereLLMProvider

        return CohereLLMProvider(cfg)
    if name == "ollama":
        from llm_providers.sovereign import OllamaLLMProvider

        return OllamaLLMProvider(cfg)
    if name in {"openai_compatible_local", "vllm"}:
        from llm_providers.sovereign import OpenAICompatibleLocalLLMProvider

        return OpenAICompatibleLocalLLMProvider(cfg)

    raise ValueError(f"Unsupported LLM_PROVIDER: '{cfg.llm_provider}'")


def get_embedding_provider(settings: Settings = None) -> EmbeddingProvider:  # type: ignore[assignment]
    cfg = settings or get_settings()
    cfg.validate_provider_policy()
    name = cfg.embedding_provider.lower()

    if name == "mock":
        return MockEmbeddingProvider(dimension=cfg.embedding_dim)
    if name == "bedrock":
        from llm_providers.cloud import AWSBedrockEmbeddingProvider

        return AWSBedrockEmbeddingProvider(cfg)
    if name == "cohere":
        from llm_providers.cloud import CohereEmbeddingProvider

        return CohereEmbeddingProvider(cfg)
    if name == "ollama":
        from llm_providers.sovereign import OllamaEmbeddingProvider

        return OllamaEmbeddingProvider(cfg)
    if name in {"sentence_transformers", "local"}:
        from llm_providers.sovereign import SentenceTransformerEmbeddingProvider

        return SentenceTransformerEmbeddingProvider(cfg)

    raise ValueError(f"Unsupported EMBEDDING_PROVIDER: '{cfg.embedding_provider}'")
