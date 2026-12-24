"""FastAPI v1 entrypoint exposing every guide-03 route."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .dependencies import AppContainer, build_container
from .errors import install_error_handlers
from .middleware import install_middleware
from .routes import answers, collections, documents, exports, health, jobs, questions, sources, views


def create_app(container: AppContainer | None = None) -> FastAPI:
    app = FastAPI(title="Patram 1.5 Multi-Document QA API", version="0.1.0")
    app.state.container = container or build_container()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_middleware(app)
    install_error_handlers(app)

    for router in (
        health.router,
        collections.router,
        documents.router,
        jobs.router,
        questions.router,
        answers.router,
        sources.router,
        views.router,
        exports.router,
    ):
        app.include_router(router, prefix="/v1")
    if Path("apps/web/dist/index.html").is_file():
        app.mount("/", StaticFiles(directory="apps/web/dist", html=True), name="web")
    return app


app = create_app()
