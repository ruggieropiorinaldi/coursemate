"""FastAPI application: creates the container and registers the routers."""
from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api.container import Container
from app.api.routers import auth, chat, courses, documents
from app.config import Settings, get_settings
from app.domain.entities import Role

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="CourseMate API", version="1.0.0")
    app.state.container = container or Container(settings)

    # The default teacher account, created at the first start.
    app.state.container.auth_service.ensure_user(
        settings.teacher_email, settings.teacher_password, settings.teacher_name, Role.TEACHER
    )

    for r in (auth.router, courses.router, documents.router, chat.router):
        app.include_router(r)

    @app.get("/api/health", tags=["health"])
    def health():
        s = app.state.container.settings
        return {
            "status": "ok",
            "llm_provider": s.llm_provider,
            "embedding_provider": s.embedding_provider,
            "vector_store": s.vector_store,
            "chunking_strategy": s.chunking_strategy,
        }

    return app
