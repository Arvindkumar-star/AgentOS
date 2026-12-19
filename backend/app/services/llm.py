"""Groq LLM adapter (swappable via Settings.llm_provider).

Uses Groq's OpenAI-compatible HTTP endpoint via `httpx` (already installed),
and cleanly swaps to LangChain `ChatGroq` once LangGraph agents are wired.
"""

from typing import Any

import httpx

from app.core.config import Settings

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqLLMService:
    def __init__(self, settings: Settings) -> None:
        self.provider = settings.llm_provider
        self.model = settings.default_model
        self.api_key = settings.groq_api_key
        self.configured = bool(self.api_key)

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        if not self.configured:
            raise RuntimeError("GROQ_API_KEY is not configured in backend/.env.")

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                GROQ_CHAT_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]["message"]["content"]
        return {
            "provider": "groq",
            "model": data.get("model", self.model),
            "content": choice,
            "usage": data.get("usage", {}),
        }

