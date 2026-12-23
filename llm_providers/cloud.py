"""Cloud LLM & Embedding adapters (AWS Bedrock primary, Cohere optional).

Every outbound call invokes `settings.assert_outbound_allowed(...)` so sovereign
deployments can never leak clinical text or PHI to external cloud services.
"""

from __future__ import annotations

import json
from typing import List

from core.config import Settings
from llm_providers.base import EmbeddingProvider, LLMProvider


class AWSBedrockLLMProvider(LLMProvider):
    provider_name = "bedrock"
    is_cloud = True

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.assert_outbound_allowed(self.provider_name, purpose="LLM")
        self.model_id = settings.bedrock_llm_model_id
        self.region = settings.aws_region

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        self.settings.assert_outbound_allowed(self.provider_name, purpose="LLM")
        import boto3  # type: ignore

        client = boto3.client("bedrock-runtime", region_name=self.region)
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        response = client.invoke_model(
            modelId=self.model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        payload = json.loads(response["body"].read())
        return str(payload["content"][0]["text"])


class AWSBedrockEmbeddingProvider(EmbeddingProvider):
    provider_name = "bedrock"
    is_cloud = True

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.assert_outbound_allowed(self.provider_name, purpose="embedding")
        self.model_id = settings.bedrock_embedding_model_id
        self.region = settings.aws_region
        self.dimension = settings.embedding_dim

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        self.settings.assert_outbound_allowed(self.provider_name, purpose="embedding")
        import boto3  # type: ignore

        client = boto3.client("bedrock-runtime", region_name=self.region)
        body = {"texts": texts, "input_type": "search_document"}
        response = client.invoke_model(
            modelId=self.model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        payload = json.loads(response["body"].read())
        return payload["embeddings"]


class CohereLLMProvider(LLMProvider):
    provider_name = "cohere"
    is_cloud = True

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.assert_outbound_allowed(self.provider_name, purpose="LLM")
        self.model = settings.cohere_llm_model
        self.api_key = settings.cohere_api_key

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        self.settings.assert_outbound_allowed(self.provider_name, purpose="LLM")
        import cohere  # type: ignore

        client = cohere.Client(api_key=self.api_key)
        response = client.chat(
            model=self.model,
            preamble=system_prompt,
            message=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return str(response.text)


class CohereEmbeddingProvider(EmbeddingProvider):
    provider_name = "cohere"
    is_cloud = True

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.assert_outbound_allowed(self.provider_name, purpose="embedding")
        self.model = settings.cohere_embedding_model
        self.api_key = settings.cohere_api_key
        self.dimension = settings.embedding_dim

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        self.settings.assert_outbound_allowed(self.provider_name, purpose="embedding")
        import cohere  # type: ignore

        client = cohere.Client(api_key=self.api_key)
        response = client.embed(
            texts=texts,
            model=self.model,
            input_type="search_document",
        )
        return [list(vec) for vec in response.embeddings]
