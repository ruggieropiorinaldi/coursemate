"""Adapters for Ollama (local models).

Adapter pattern: they turn the Ollama HTTP API into the LLMProvider and
EmbeddingProvider ports of the domain.
"""
from __future__ import annotations

import httpx

from app.domain.ports import EmbeddingProvider, LLMProvider


class OllamaLLM(LLMProvider):
    def __init__(self, base_url: str, model: str, temperature: float = 0.0, timeout: float = 180.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.name = f"ollama:{model}"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = httpx.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "options": {"temperature": self.temperature},
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()["message"]["content"]


class OllamaEmbeddings(EmbeddingProvider):
    def __init__(self, base_url: str, model: str, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.name = f"ollama:{model}"

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = httpx.post(
            f"{self.base_url}/api/embed",
            json={"model": self.model, "input": texts},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()["embeddings"]
