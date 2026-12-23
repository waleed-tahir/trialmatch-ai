"""LLM-powered criteria parser with schema validation and error-feedback retries."""

from __future__ import annotations

import json
import re
from typing import Optional

from pydantic import ValidationError

from core.models import ParsedCriteriaPayload
from llm_providers.base import LLMProvider
from prompts.registry import PromptAdapter, get_prompt_adapter


def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class CriteriaParser:
    """Converts raw ClinicalTrials.gov eligibilityCriteria text into validated JSON."""

    def __init__(
        self,
        llm_provider: LLMProvider,
        prompt_adapter: Optional[PromptAdapter] = None,
        max_retries: int = 2,
    ) -> None:
        self.llm = llm_provider
        self.prompts = prompt_adapter or get_prompt_adapter("default")
        self.max_retries = max_retries

    def parse(self, nct_id: str, raw_eligibility_criteria: str) -> ParsedCriteriaPayload:
        last_error: Optional[str] = None

        for attempt in range(self.max_retries + 1):
            rendered = self.prompts.render(
                "parse_criteria",
                {
                    "nct_id": nct_id,
                    "raw_criteria": raw_eligibility_criteria,
                    "validation_error": last_error,
                },
            )
            raw_output = self.llm.generate(
                system_prompt=rendered.system_prompt,
                user_prompt=rendered.user_prompt,
                temperature=0.0,
            )
            cleaned = _strip_json_fences(raw_output)
            try:
                data = json.loads(cleaned)
                if "nct_id" not in data:
                    data["nct_id"] = nct_id
                return ParsedCriteriaPayload.model_validate(data)
            except (json.JSONDecodeError, ValidationError) as exc:
                last_error = f"Attempt {attempt + 1} failed: {exc}"

        raise ValueError(
            f"Failed to parse eligibility criteria for {nct_id} after "
            f"{self.max_retries + 1} attempts. Last error: {last_error}"
        )
