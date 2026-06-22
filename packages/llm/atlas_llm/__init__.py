"""LLM Provider Layer — stub M0; OpenRouter adapter en M3."""

from typing import Protocol


class LLMProvider(Protocol):
    provider_id: str

    async def chat_completion(self, messages: list, tools: list | None, model_role: str) -> dict: ...
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
