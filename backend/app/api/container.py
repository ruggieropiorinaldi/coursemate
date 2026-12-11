"""Composition root (Dependency Injection).

This is the ONLY place where the concrete objects are created and connected.
It runs once, when the application starts:

    1. repositories (database)
    2. observers of the document status
    3. adapters chosen by ProviderFactory from the .env file (LLM, embeddings,
       vector store, chunking)
    4. services, which receive everything they need in their constructor

The routers then get the services through FastAPI's Depends (see deps.py).
The tests build the same Container but pass fake adapters (see tests/conftest.py).
"""
from app.application.auth_service import AuthService
from app.application.course_service import CourseService
from app.application.ingestion_pipeline import PdfIngestionPipeline
from app.application.ingestion_service import IngestionService
from app.application.rag_service import RAGService
from app.config import Settings
from app.domain.events import DocumentStatusPublisher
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
    def __init__(self, settings: Settings, llm=None, embeddings=None, vector_store=None,
                 chunking=None, loader=None):
        # llm, embeddings, vector_store, chunking and loader are normally None:
        # then the real ones are created below. The tests pass fake ones instead.
        self.settings = settings

        # 1. Repositories (database access)
        sessions = make_session_factory(settings.database_url)
        self.users = SqlUserRepository(sessions)
        self.courses = SqlCourseRepository(sessions)
        self.documents = SqlDocumentRepository(sessions)
        self.interactions = SqlInteractionRepository(sessions)

        # 2. Observer: who is told when a document changes status
        self.status_publisher = DocumentStatusPublisher()
        self.status_publisher.subscribe(DatabaseStatusObserver(self.documents))
        self.status_publisher.subscribe(LoggingStatusObserver())

        # 3. Adapters chosen from the .env file (Factory Method)
        factory = ProviderFactory(settings)
        self.llm = llm or factory.create_llm()
        self.embeddings = embeddings or factory.create_embeddings()
        self.vector_store = vector_store or factory.create_vector_store()
        self.chunking = chunking or factory.create_chunking()
        self.loader = loader or PyMuPDFLoader()

        # 4. Services: each one receives its dependencies in the constructor
        self.auth_service = AuthService(self.users, settings.jwt_secret,
                                        settings.jwt_expire_minutes)
        self.course_service = CourseService(self.courses, self.interactions)
        self.rag_service = RAGService(self.llm, self.embeddings, self.vector_store,
                                      self.interactions, settings.top_k,
                                      settings.relevance_threshold)
        pipeline = PdfIngestionPipeline(self.status_publisher, self.loader, self.chunking,
                                        self.embeddings, self.vector_store)
        self.ingestion_service = IngestionService(self.documents, pipeline, self.vector_store,
                                                  settings.upload_dir)
