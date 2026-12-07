"""Adapters for the OpenAI API (cloud alternative).

Same ports as the Ollama adapters: switching from one to the other only
needs LLM_PROVIDER=openai (and EMBEDDING_PROVIDER=openai) in .env.
"""
from __future__ import annotations

import httpx

from app.domain.ports import EmbeddingProvider, LLMProvider


class OpenAILLM(LLMProvider):
    def __init__(self, api_key: str, model: str, base_url: str = "https://api.openai.com/v1",
                 temperature: float = 0.0, timeout: float = 120.0):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is missing in .env")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.timeout = timeout
        self.name = f"openai:{model}"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "temperature": self.temperature,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


class OpenAIEmbeddings(EmbeddingProvider):
    def __init__(self, api_key: str, model: str, base_url: str = "https://api.openai.com/v1",
                 timeout: float = 120.0):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is missing in .env")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.name = f"openai:{model}"

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = httpx.post(
            f"{self.base_url}/embeddings",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "input": texts},
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = sorted(response.json()["data"], key=lambda d: d["index"])
        return [d["embedding"] for d in data]
