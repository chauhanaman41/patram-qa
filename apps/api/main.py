"""FastAPI v1 entrypoint exposing every guide-03 route."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .dependencies import AppContainer, build_container
from .errors import install_error_handlers
from .middleware import install_middleware
from .routes import (
    answers,
    collections,
    docs,
    documents,
    exports,
    health,
    jobs,
    questions,
    runs,
    sources,
    views,
)


def create_app(container: AppContainer | None = None) -> FastAPI:
    app = FastAPI(
        title="Patram 1.5 Multi-Document QA API",
        version="0.1.0",
        docs_url="/v1/swagger",
        redoc_url="/v1/redoc",
    )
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
        runs.router,
        docs.router,
    ):
        app.include_router(router, prefix="/v1")
    dist_dir = Path("apps/web/dist")
    index_file = dist_dir / "index.html"
    if index_file.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str) -> FileResponse:
            if full_path == "v1" or full_path.startswith("v1/"):
                raise HTTPException(status_code=404, detail="API route not found")
            candidate = (dist_dir / full_path).resolve()
            if full_path and candidate.is_file() and candidate.is_relative_to(dist_dir.resolve()):
                return FileResponse(candidate)
            return FileResponse(index_file)

    return app


app = create_app()
