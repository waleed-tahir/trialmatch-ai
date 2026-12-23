"""Unit tests ensuring sovereign mode blocks all outbound cloud LLM/embedding calls."""

import pytest

from core.config import DeploymentMode, Settings, SovereignModeViolationError
from llm_providers.factory import get_embedding_provider, get_llm_provider


def test_sovereign_mode_blocks_bedrock_llm():
    cfg = Settings(
        deployment_mode=DeploymentMode.SOVEREIGN,
        llm_provider="bedrock",
        embedding_provider="mock",
    )
    with pytest.raises(SovereignModeViolationError):
        get_llm_provider(cfg)


def test_sovereign_mode_blocks_cohere_embedding():
    cfg = Settings(
        deployment_mode=DeploymentMode.SOVEREIGN,
        llm_provider="mock",
        embedding_provider="cohere",
    )
    with pytest.raises(SovereignModeViolationError):
        get_embedding_provider(cfg)


def test_sovereign_mode_allows_local_mock_and_ollama():
    cfg = Settings(
        deployment_mode=DeploymentMode.SOVEREIGN,
        llm_provider="mock",
        embedding_provider="mock",
    )
    llm = get_llm_provider(cfg)
    emb = get_embedding_provider(cfg)
    assert llm.is_cloud is False
    assert emb.is_cloud is False
