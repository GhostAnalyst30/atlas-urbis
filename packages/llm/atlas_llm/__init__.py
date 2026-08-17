"""LLM Provider Layer + Atlas AI grounded assistant."""

from typing import Protocol

from atlas_llm.assistant import answer

__all__ = ["LLMProvider", "answer"]


class LLMProvider(Protocol):
    provider_id: str

    async def chat_completion(self, messages: list, tools: list | None, model_role: str) -> dict: ...
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
