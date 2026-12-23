"""Framework-agnostic prompt registry and optional framework adapters."""

from prompts.registry import (
    DefaultPromptRegistry,
    PromptAdapter,
    RenderedPrompt,
    get_prompt_adapter,
    register_prompt_adapter,
)

__all__ = [
    "DefaultPromptRegistry",
    "PromptAdapter",
    "RenderedPrompt",
    "get_prompt_adapter",
    "register_prompt_adapter",
]
