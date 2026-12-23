"""Versioned YAML/Jinja2 prompt registry with pluggable framework adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Optional, Protocol

import yaml
from jinja2 import Template
from pydantic import BaseModel

DEFAULT_PROMPTS_DIR = Path(__file__).parent / "default"


class RenderedPrompt(BaseModel):
    name: str
    version: str
    system_prompt: str
    user_prompt: str
    adapter: str = "default"


class PromptAdapter(Protocol):
    """Interface for plugging in LangChain, LangGraph, DSPy, or LlamaIndex adapters."""

    adapter_name: str

    def render(self, prompt_name: str, variables: Dict[str, Any]) -> RenderedPrompt:
        ...


class DefaultPromptRegistry:
    """Framework-agnostic prompt loader backed by plain YAML + Jinja2 templates."""

    adapter_name = "default"

    def __init__(self, prompts_dir: Optional[Path] = None) -> None:
        self.prompts_dir = prompts_dir or DEFAULT_PROMPTS_DIR
        self._cache: Dict[str, Dict[str, Any]] = {}

    def load_template(self, prompt_name: str) -> Dict[str, Any]:
        if prompt_name not in self._cache:
            path = self.prompts_dir / f"{prompt_name}.yaml"
            if not path.exists():
                raise FileNotFoundError(f"Prompt template not found: {path}")
            with path.open("r", encoding="utf-8") as fh:
                self._cache[prompt_name] = yaml.safe_load(fh)
        return self._cache[prompt_name]

    def render(self, prompt_name: str, variables: Dict[str, Any]) -> RenderedPrompt:
        data = self.load_template(prompt_name)
        user_prompt = Template(data["user_template"]).render(**variables).strip()
        return RenderedPrompt(
            name=data["name"],
            version=str(data.get("version", "1.0.0")),
            system_prompt=data["system_prompt"].strip(),
            user_prompt=user_prompt,
            adapter=self.adapter_name,
        )


_ADAPTER_FACTORIES: Dict[str, Callable[[], PromptAdapter]] = {
    "default": DefaultPromptRegistry,
}


def register_prompt_adapter(name: str, factory: Callable[[], PromptAdapter]) -> None:
    _ADAPTER_FACTORIES[name.strip().lower()] = factory


def get_prompt_adapter(name: str = "default") -> PromptAdapter:
    key = name.strip().lower()
    if key == "langchain" and key not in _ADAPTER_FACTORIES:
        from prompts.adapters.langchain_adapter import LangChainPromptAdapter

        register_prompt_adapter("langchain", LangChainPromptAdapter)
    if key not in _ADAPTER_FACTORIES:
        available = ", ".join(sorted(_ADAPTER_FACTORIES.keys()))
        raise ValueError(f"Unknown prompt adapter '{name}'. Available: {available}")
    return _ADAPTER_FACTORIES[key]()
