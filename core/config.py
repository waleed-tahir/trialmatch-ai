"""Environment-driven application configuration with sovereign-mode enforcement."""

from __future__ import annotations

import os
from enum import Enum
from functools import lru_cache
from typing import List

from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


class DeploymentMode(str, Enum):
    CLOUD = "cloud"
    SOVEREIGN = "sovereign"


class SovereignModeViolationError(RuntimeError):
    """Raised when outbound cloud LLM/embedding calls are attempted in sovereign mode."""


CLOUD_LLM_PROVIDERS = {"bedrock", "cohere"}
CLOUD_EMBEDDING_PROVIDERS = {"bedrock", "cohere"}


class Settings(BaseModel):
    deployment_mode: DeploymentMode = Field(
        default_factory=lambda: DeploymentMode(
            os.getenv("DEPLOYMENT_MODE", "sovereign").strip().lower()
        )
    )
    llm_provider: str = Field(
        default_factory=lambda: os.getenv("LLM_PROVIDER", "mock").strip().lower()
    )
    embedding_provider: str = Field(
        default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "mock").strip().lower()
    )
    embedding_dim: int = Field(
        default_factory=lambda: int(os.getenv("EMBEDDING_DIM", "384"))
    )
    prompt_adapter: str = Field(
        default_factory=lambda: os.getenv("PROMPT_ADAPTER", "default").strip().lower()
    )

    # AWS Bedrock (Cloud mode)
    aws_region: str = Field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    bedrock_llm_model_id: str = Field(
        default_factory=lambda: os.getenv(
            "BEDROCK_LLM_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0"
        )
    )
    bedrock_embedding_model_id: str = Field(
        default_factory=lambda: os.getenv(
            "BEDROCK_EMBEDDING_MODEL_ID", "cohere.embed-english-v3"
        )
    )

    # Cohere Direct API (Cloud mode)
    cohere_api_key: str = Field(default_factory=lambda: os.getenv("COHERE_API_KEY", ""))
    cohere_llm_model: str = Field(
        default_factory=lambda: os.getenv("COHERE_LLM_MODEL", "command-r-plus")
    )
    cohere_embedding_model: str = Field(
        default_factory=lambda: os.getenv("COHERE_EMBEDDING_MODEL", "embed-english-v3.0")
    )

    # Sovereign Local LLM & Embeddings
    ollama_base_url: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    ollama_llm_model: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_LLM_MODEL", "llama3.1:8b")
    )
    ollama_embedding_model: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
    )
    local_openai_base_url: str = Field(
        default_factory=lambda: os.getenv("LOCAL_OPENAI_BASE_URL", "http://localhost:8000/v1")
    )
    local_openai_model: str = Field(
        default_factory=lambda: os.getenv("LOCAL_OPENAI_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    )
    sentence_transformers_model: str = Field(
        default_factory=lambda: os.getenv(
            "SENTENCE_TRANSFORMERS_MODEL", "BAAI/bge-small-en-v1.5"
        )
    )

    # ClinicalTrials.gov
    clinicaltrials_api_base: str = Field(
        default_factory=lambda: os.getenv(
            "CLINICALTRIALS_API_BASE", "https://clinicaltrials.gov/api/v2/studies"
        )
    )
    allow_mock_trial_fallback: bool = Field(
        default_factory=lambda: os.getenv("ALLOW_MOCK_TRIAL_FALLBACK", "true").lower()
        in {"1", "true", "yes"}
    )

    # Storage backend: "memory" | "docker"
    data_backend: str = Field(
        default_factory=lambda: os.getenv("DATA_BACKEND", "memory").strip().lower()
    )

    # Neo4j
    neo4j_uri: str = Field(
        default_factory=lambda: os.getenv("NEO4J_URI", "bolt://localhost:7687")
    )
    neo4j_user: str = Field(default_factory=lambda: os.getenv("NEO4J_USER", "neo4j"))
    neo4j_password: str = Field(
        default_factory=lambda: os.getenv("NEO4J_PASSWORD", "trialmatch_dev_password")
    )
    neo4j_database: str = Field(default_factory=lambda: os.getenv("NEO4J_DATABASE", "neo4j"))

    # Milvus
    milvus_host: str = Field(default_factory=lambda: os.getenv("MILVUS_HOST", "localhost"))
    milvus_port: int = Field(default_factory=lambda: int(os.getenv("MILVUS_PORT", "19530")))
    milvus_collection: str = Field(
        default_factory=lambda: os.getenv("MILVUS_COLLECTION", "clinical_documents")
    )
    milvus_top_k: int = Field(default_factory=lambda: int(os.getenv("MILVUS_TOP_K", "4")))

    # API
    cors_origins_raw: str = Field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
    )

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    def assert_outbound_allowed(self, provider_name: str, purpose: str = "LLM") -> None:
        """Block outbound cloud calls strictly when running in sovereign mode."""
        if self.deployment_mode == DeploymentMode.SOVEREIGN:
            raise SovereignModeViolationError(
                f"Blocked outbound {purpose} call to cloud provider '{provider_name}' "
                "because DEPLOYMENT_MODE=sovereign enforces zero-egress execution."
            )

    def validate_provider_policy(self) -> None:
        """Validate configured LLM and embedding providers against deployment policy."""
        if self.deployment_mode == DeploymentMode.SOVEREIGN:
            if self.llm_provider in CLOUD_LLM_PROVIDERS:
                self.assert_outbound_allowed(self.llm_provider, purpose="LLM")
            if self.embedding_provider in CLOUD_EMBEDDING_PROVIDERS:
                self.assert_outbound_allowed(self.embedding_provider, purpose="embedding")

    @property
    def mode_label(self) -> str:
        if self.deployment_mode == DeploymentMode.CLOUD:
            label = "AWS Bedrock" if self.llm_provider == "bedrock" else self.llm_provider.title()
            return f"Cloud: {label}"
        local_name = {
            "ollama": f"Local LLM (Ollama)",
            "openai_compatible_local": "Local LLM (vLLM)",
            "mock": "Local LLM (Offline Mock)",
        }.get(self.llm_provider, f"Local LLM ({self.llm_provider})")
        return f"Sovereign: {local_name}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_provider_policy()
    return settings
