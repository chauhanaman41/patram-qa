import json
from pathlib import Path

import httpx
import numpy as np
import pytest
from apps.api.dependencies import build_container
from apps.api.main import create_app
from evaluation.chart_sample import sample
from evaluation.summary import summary
from fastapi.testclient import TestClient

from patram_qa.readers.scan import grid


def test_sample_and_partial_run(tmp_path: Path):
    groups = [0] * 1250 + [1] * 1250
    indices = sample(groups)
    assert len(set(indices)) == 200 and indices == sample(groups)
    assert sum(groups[i] for i in indices) == 100
    out = tmp_path / "chartqa" / "nf4"
    out.mkdir(parents=True)
    (out / "scores.json").write_text(json.dumps({"precision": "nf4", "scores": {"combined": {"total": 120}}}))
    assert "chart" not in summary(tmp_path)


def test_grid_requires_complete_rules():
    ink = np.zeros((400, 600), dtype=bool)
    ink[[40, 120, 200], 80:451] = True
    ink[40:201, [80, 220, 450]] = True
    assert grid(ink) == ([80, 220, 450], [40, 120, 200])
    ink[50:106, 220] = False
    assert grid(ink) is None
    assert grid(np.zeros_like(ink)) is None


def test_http_ready_checks_live_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PATRAM_READER", "http")
    container = build_container(db_path=str(tmp_path / "db"), objects_dir=str(tmp_path / "objects"))
    cfg = container.settings.inference
    url = cfg.model_endpoint.rstrip("/") + "/health/live"
    payload = {"weights_ready": True, "model_revision": cfg.model_revision, "precision": cfg.precision}

    def probe(address, **kwargs):
        assert address == url
        return httpx.Response(200, request=httpx.Request("GET", address), json=payload)

    monkeypatch.setattr(httpx, "get", probe)
    try:
        with TestClient(create_app(container)) as client:
            assert client.get("/v1/health/ready").status_code == 200
            payload["precision"] = "wrong"
            assert client.get("/v1/health/ready").status_code == 503

            def offline(*args, **kwargs):
                raise httpx.ConnectTimeout("offline")

            monkeypatch.setattr(httpx, "get", offline)
            assert client.get("/v1/health/ready").json()["status"] == "model_unreachable"
    finally:
        container.repo.close()


def test_run_listing_omits_other_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from apps.api.routes.runs import list_runs

    monkeypatch.chdir(tmp_path)
    root = tmp_path / "var/runs"
    root.mkdir(parents=True)
    (root / "private.json").write_text('{"query":"confidential"}')
    assert "confidential" not in json.dumps(list_runs())
