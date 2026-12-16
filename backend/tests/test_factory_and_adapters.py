"""Factory Method and adapters: the provider is chosen only by configuration."""
import pymupdf
import httpx
import pytest

from app.config import Settings
from app.infrastructure.chunking.strategies import FixedSizeChunking, PageChunking, RecursiveChunking
from app.infrastructure.factory import ProviderFactory
from app.infrastructure.llm.ollama import OllamaEmbeddings, OllamaLLM
from app.infrastructure.llm.openai import OpenAILLM
from app.infrastructure.pdf.pymupdf_loader import PyMuPDFLoader
from app.infrastructure.vectorstore.chroma import InMemoryVectorStore


def test_factory_creates_ollama_by_default():
    f = ProviderFactory(Settings())
    assert isinstance(f.create_llm(), OllamaLLM)
    assert isinstance(f.create_embeddings(), OllamaEmbeddings)


def test_factory_switches_to_openai_with_one_setting():
    f = ProviderFactory(Settings(llm_provider="openai", openai_api_key="sk-test"))
    assert isinstance(f.create_llm(), OpenAILLM)


def test_factory_chunking_and_store():
    assert isinstance(ProviderFactory(Settings(chunking_strategy="fixed")).create_chunking(), FixedSizeChunking)
    assert isinstance(ProviderFactory(Settings()).create_chunking(), RecursiveChunking)
    assert isinstance(ProviderFactory(Settings(chunking_strategy="page")).create_chunking(), PageChunking)
    assert isinstance(ProviderFactory(Settings(vector_store="memory")).create_vector_store(), InMemoryVectorStore)


def test_factory_rejects_unknown_provider():
    with pytest.raises(ValueError):
        ProviderFactory(Settings(llm_provider="nope")).create_llm()


def test_ollama_adapter_translates_the_api(monkeypatch):
    def fake_post(url, json, timeout):
        assert url.endswith("/api/chat")
        assert json["messages"][0]["role"] == "system"
        assert json["options"]["temperature"] == 0.0
        return httpx.Response(200, json={"message": {"content": "hello"}},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    assert OllamaLLM("http://x", "m").generate("sys", "user") == "hello"


def test_pdf_loader_keeps_page_numbers(tmp_path):
    path = tmp_path / "t.pdf"
    doc = pymupdf.open()
    for text in ["First page about Strategy", "", "Third page about Observer"]:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(path)
    pages = PyMuPDFLoader().load(str(path))
    assert [p.number for p in pages] == [1, 3]  # the empty page is skipped
    assert "Observer" in pages[1].text
