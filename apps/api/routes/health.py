"""Liveness and dependency readiness probes."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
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
    cfg = c.settings.inference
    present = bool(patram["ready_files"])
    issue = "missing_weights"
    if cfg.reader == "http":
        try:
            health = (
                httpx.get(cfg.model_endpoint.rstrip("/") + "/health/live", timeout=2.0, trust_env=False)
                .raise_for_status()
                .json()
            )
            present = isinstance(health, dict) and health.get("weights_ready") is True
            if present and (
                health.get("model_revision") != cfg.model_revision
                or health.get("precision") != cfg.precision
                or health.get("adapter_revision") != cfg.adapter_revision
            ):
                issue = "model_configuration_mismatch"
                present = False
        except (httpx.HTTPError, ValueError):
            issue = "model_unreachable"
            present = False
    available = cfg.reader == "native" or present
    if not available:
        response.status_code = 503
    return {
        "status": "ready" if available else issue,
        "precision": c.settings.inference.precision if cfg.reader != "native" else None,
        "neural_search": c.settings.search.neural,
        "reader": c.settings.inference.reader,
        "storage_backend": c.settings.storage.backend,
        "patram_weights_present": present,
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
