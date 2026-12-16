"""ProviderFactory (Factory Method).

The only place that reads the provider names from the settings and creates
the concrete adapters. To add a new provider (for example another LLM),
write a new adapter class and add one branch here: the rest of the code
does not change.
"""
from app.config import Settings
from app.domain.ports import ChunkingStrategy, EmbeddingProvider, LLMProvider, VectorStore


class ProviderFactory:
    def __init__(self, settings: Settings):
        self.s = settings

    def create_llm(self) -> LLMProvider:
        name = self.s.llm_provider.lower()
        if name == "ollama":
            from app.infrastructure.llm.ollama import OllamaLLM

            return OllamaLLM(self.s.ollama_url, self.s.ollama_llm_model,
                             self.s.llm_temperature, self.s.llm_timeout_s)
        if name == "openai":
            from app.infrastructure.llm.openai import OpenAILLM

            return OpenAILLM(self.s.openai_api_key, self.s.openai_llm_model,
                             self.s.openai_base_url, self.s.llm_temperature, self.s.llm_timeout_s)
        raise ValueError(f"Unknown LLM_PROVIDER: {self.s.llm_provider}")

    def create_embeddings(self) -> EmbeddingProvider:
        name = self.s.embedding_provider.lower()
        if name == "ollama":
            from app.infrastructure.llm.ollama import OllamaEmbeddings

            return OllamaEmbeddings(self.s.ollama_url, self.s.ollama_embedding_model)
        if name == "openai":
            from app.infrastructure.llm.openai import OpenAIEmbeddings

            return OpenAIEmbeddings(self.s.openai_api_key, self.s.openai_embedding_model,
                                    self.s.openai_base_url)
        raise ValueError(f"Unknown EMBEDDING_PROVIDER: {self.s.embedding_provider}")

    def create_vector_store(self) -> VectorStore:
        name = self.s.vector_store.lower()
        if name == "chroma":
            from app.infrastructure.vectorstore.chroma import ChromaVectorStore

            return ChromaVectorStore(self.s.chroma_host, self.s.chroma_port,
                                     self.s.chroma_collection)
        if name == "memory":
            from app.infrastructure.vectorstore.chroma import InMemoryVectorStore

            return InMemoryVectorStore()
        raise ValueError(f"Unknown VECTOR_STORE: {self.s.vector_store}")

    def create_chunking(self) -> ChunkingStrategy:
        name = self.s.chunking_strategy.lower()
        from app.infrastructure.chunking.strategies import (FixedSizeChunking, PageChunking,
                                                          RecursiveChunking)

        if name == "recursive":
            return RecursiveChunking(self.s.chunk_size, self.s.chunk_overlap)
        if name == "fixed":
            return FixedSizeChunking(self.s.chunk_size, self.s.chunk_overlap)
        if name == "page":
            return PageChunking()
        raise ValueError(f"Unknown CHUNKING_STRATEGY: {self.s.chunking_strategy}")
