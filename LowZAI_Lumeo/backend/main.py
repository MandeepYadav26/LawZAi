"""LowZAI FastAPI application entrypoint (Lumeo HTML/CSS Edition)."""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import ROOT_DIR, settings
from backend.controllers.app_controller import AppController, get_controller
from backend.routes import auth_router, chat_router, law_router, traffic_router
from backend.schemas.api_schemas import HealthResponse

FRONTEND_DIR: Path = ROOT_DIR / "frontend"


def create_app() -> FastAPI:
    """Construct and configure the LowZAI FastAPI instance."""
    app = FastAPI(
        title="LowZAI – Indian Legal Intelligence API (Lumeo Edition)",
        description=(
            "RAG-powered Indian Legal Information API with a pure HTML/CSS Lumeo-style "
            "assistant interface covering Module A (Traffic Laws) and Module B "
            "(20 Indian Legal Categories)."
        ),
        version="2.0.0",
    )

    origins = list(
        dict.fromkeys(
            [
                *settings.allowed_origins,
                "http://localhost:8000",
                "http://127.0.0.1:8000",
                "http://localhost:5500",
                "http://127.0.0.1:5500",
            ]
        )
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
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

    # Serve pure HTML/CSS/JS Lumeo frontend from the same origin
    if (FRONTEND_DIR / "css").exists():
        app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    if (FRONTEND_DIR / "js").exists():
        app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

    @app.get("/", include_in_schema=False)
    def serve_frontend() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    return app


app = create_app()
