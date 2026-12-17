"""LowZAI FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.controllers.app_controller import AppController, get_controller
from backend.routes import auth_router, chat_router, law_router, traffic_router
from backend.schemas.api_schemas import HealthResponse


def create_app() -> FastAPI:
    """Construct and configure the LowZAI FastAPI instance."""
    app = FastAPI(
        title="LowZAI – Indian Legal Intelligence API",
        description=(
            "RAG-powered Indian Legal Information API covering Module A (Traffic Laws) "
            "and Module B (20 Indian Legal Categories)."
        ),
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health_check(
        controller: AppController = Depends(get_controller),
    ) -> HealthResponse:
        return controller.health()

    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(chat_router, prefix=settings.api_prefix)
    app.include_router(traffic_router, prefix=settings.api_prefix)
    app.include_router(law_router, prefix=settings.api_prefix)

    return app


app = create_app()
