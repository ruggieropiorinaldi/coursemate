"""Fake adapters for the tests. They implement the same ports as the real
adapters, so the services can be tested without Ollama, OpenAI or Chroma."""
from __future__ import annotations

import hashlib
import re

from app.domain.entities import Page
from app.domain.ports import DocumentLoader, EmbeddingProvider, LLMProvider


class FakeLLM(LLMProvider):
    name = "fake-llm"

    def __init__(self, reply: str = "Fake answer [1]"):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.reply


class FakeEmbeddings(EmbeddingProvider):
    """Bag-of-words vector: texts that share words get similar vectors."""

    name = "fake-embeddings"
    DIM = 256

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            v = [0.0] * self.DIM
            for word in re.findall(r"[a-zà-ù]{3,}", text.lower()):
                v[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.DIM] += 1.0
            out.append(v)
        return out


class FakeLoader(DocumentLoader):
    def __init__(self, pages: list[str] | None = None, fail: bool = False):
        self.pages = pages or []
        self.fail = fail

    def load(self, path: str) -> list[Page]:
        if self.fail:
            raise RuntimeError("cannot read this PDF")
        return [Page(number=i + 1, text=t) for i, t in enumerate(self.pages)]
