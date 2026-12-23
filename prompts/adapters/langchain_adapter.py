"""Example framework-specific PromptAdapter for LangChain.

If `langchain-core` is installed, this builds a genuine `ChatPromptTemplate`
from the shared YAML templates and formats it back into a `RenderedPrompt`.
If `langchain-core` is not installed, it cleanly falls back to the base Jinja2
renderer while tagging the output as adapted.
"""

from __future__ import annotations

from typing import Any, Dict

from prompts.registry import DefaultPromptRegistry, RenderedPrompt


class LangChainPromptAdapter:
    adapter_name = "langchain"

    def __init__(self) -> None:
        self._base = DefaultPromptRegistry()

    def render(self, prompt_name: str, variables: Dict[str, Any]) -> RenderedPrompt:
        rendered = self._base.render(prompt_name, variables)
        try:
            from langchain_core.prompts import ChatPromptTemplate  # type: ignore

            template = ChatPromptTemplate.from_messages(
                [
                    ("system", "{system_prompt}"),
                    ("human", "{user_prompt}"),
                ]
            )
            messages = template.format_messages(
                system_prompt=rendered.system_prompt,
                user_prompt=rendered.user_prompt,
            )
            return RenderedPrompt(
                name=rendered.name,
                version=rendered.version,
                system_prompt=str(messages[0].content),
                user_prompt=str(messages[1].content),
                adapter=self.adapter_name,
            )
        except ImportError:
            return RenderedPrompt(
                name=rendered.name,
                version=rendered.version,
                system_prompt=rendered.system_prompt,
                user_prompt=rendered.user_prompt,
                adapter=f"{self.adapter_name}-fallback",
            )
