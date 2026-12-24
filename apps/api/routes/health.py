"""Liveness and dependency readiness probes."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Request, Response

from patram_qa.readers.patram import PatramClientConfig, PatramReader

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def ready(request: Request, response: Response) -> dict[str, object]:
    c = request.app.state.container
    patram = PatramReader(PatramClientConfig(model_root=c.settings.inference.model_root)).snapshot_status()
    available = c.settings.inference.reader != "local" or bool(patram["ready_files"])
    if not available:
        response.status_code = 503
    return {
        "status": "ready" if available else "missing_weights",
        "precision": c.settings.inference.precision if c.settings.inference.reader == "local" else None,
        "neural_search": c.settings.search.neural,
        "reader": c.settings.inference.reader,
        "storage_backend": c.settings.storage.backend,
        "patram_weights_present": bool(patram["ready_files"]),
        "config_hash": c.settings.config_hash(),
    }


@router.get("/runs/finqa")
def finqa(request: Request) -> dict[str, object]:
    """Expose aggregate metrics only."""
    path = Path(request.app.state.container.settings.storage.runs_dir) / "finqa" / "scores.json"
    if not path.is_file():
        return {"available": False}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "available": True,
        **{k: data[k] for k in ("questions", "pages", "metric", "scores", "header_vs_row")},
    }
