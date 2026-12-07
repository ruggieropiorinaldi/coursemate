"""Composition root.

The one place where the concrete objects are created and connected to each
other. Services receive their dependencies through the constructor
(Dependency Injection); FastAPI's Depends then hands the services to the
routers (see deps.py). Tests build the same Container with fake adapters.
"""
from __future__ import annotations

from functools import cached_property

from app.application.auth_service import AuthService
from app.application.course_service import CourseService
from app.application.ingestion_pipeline import PdfIngestionPipeline
from app.application.ingestion_service import IngestionService
from app.application.rag_service import RAGService
from app.config import Settings
from app.domain.events import DocumentStatusPublisher
from app.domain.ports import (
    ChunkingStrategy,
    DocumentLoader,
    EmbeddingProvider,
    LLMProvider,
    VectorStore,
)
from app.infrastructure.db.models import make_session_factory
from app.infrastructure.db.repositories import (
    SqlCourseRepository,
    SqlDocumentRepository,
    SqlInteractionRepository,
    SqlUserRepository,
)
from app.infrastructure.factory import ProviderFactory
from app.infrastructure.observers import DatabaseStatusObserver, LoggingStatusObserver
from app.infrastructure.pdf.pymupdf_loader import PyMuPDFLoader


class Container:
    def __init__(
        self,
        settings: Settings,
        *,
        llm: LLMProvider | None = None,
        embeddings: EmbeddingProvider | None = None,
        vector_store: VectorStore | None = None,
        chunking: ChunkingStrategy | None = None,
        loader: DocumentLoader | None = None,
    ) -> None:
        self.settings = settings
        self.factory = ProviderFactory(settings)
        # Optional overrides, used by the tests to inject fake adapters.
        self._llm, self._embeddings, self._vector_store = llm, embeddings, vector_store
        self._chunking, self._loader = chunking, loader

        self.sessions = make_session_factory(settings.database_url)
        self.users = SqlUserRepository(self.sessions)
        self.courses = SqlCourseRepository(self.sessions)
        self.documents = SqlDocumentRepository(self.sessions)
        self.interactions = SqlInteractionRepository(self.sessions)

        self.status_publisher = DocumentStatusPublisher()
        self.status_publisher.subscribe(DatabaseStatusObserver(self.documents))
        self.status_publisher.subscribe(LoggingStatusObserver())

        self.auth_service = AuthService(self.users, settings.jwt_secret, settings.jwt_expire_minutes)
        self.course_service = CourseService(self.courses, self.interactions)

    # Adapters are created on first use, so the API can start even if a
    # service (for example Ollama) is still loading.
    @cached_property
    def llm(self) -> LLMProvider:
        return self._llm or self.factory.create_llm()

    @cached_property
    def embeddings(self) -> EmbeddingProvider:
        return self._embeddings or self.factory.create_embeddings()

    @cached_property
    def vector_store(self) -> VectorStore:
        return self._vector_store or self.factory.create_vector_store()

    @cached_property
    def chunking(self) -> ChunkingStrategy:
        return self._chunking or self.factory.create_chunking()

    @cached_property
    def loader(self) -> DocumentLoader:
        return self._loader or PyMuPDFLoader()

    @cached_property
    def rag_service(self) -> RAGService:
        return RAGService(self.llm, self.embeddings, self.vector_store, self.interactions,
                          self.settings.top_k, self.settings.relevance_threshold)

    @cached_property
    def ingestion_service(self) -> IngestionService:
        pipeline = PdfIngestionPipeline(self.status_publisher, self.loader, self.chunking,
                                        self.embeddings, self.vector_store)
        return IngestionService(self.documents, pipeline, self.vector_store,
                                self.settings.upload_dir)
