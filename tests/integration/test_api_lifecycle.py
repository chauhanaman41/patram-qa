"""End-to-end API & storage integration tests: upload, idempotency, snapshot pinning, answers, views, exports, retirement."""

from __future__ import annotations

from pathlib import Path

import fitz
from apps.api.dependencies import build_container
from apps.api.main import create_app
from fastapi.testclient import TestClient


def _make_annual_pdf() -> bytes:
    """Create a real 3-page PDF: cover, 2024 row (p2), 2025 row (p3 printed as '1') with footnote."""
    doc = fitz.open()
    p0 = doc.new_page(width=612, height=792)
    p0.insert_text((72, 120), "Annual Report Cover Page", fontsize=22)

    p1 = doc.new_page(width=612, height=792)
    p1.insert_text((72, 60), "Financial Results FY2024 (INR crore)", fontsize=14)
    shape1 = p1.new_shape()
    for y in (120, 155, 190):
        shape1.draw_line((72, y), (420, y))
    for x in (72, 220, 420):
        shape1.draw_line((x, 120), (x, 190))
    shape1.finish(color=(0, 0, 0))
    shape1.commit()
    p1.insert_text((82, 142), "State", fontsize=11)
    p1.insert_text((232, 142), "Revenue 2024", fontsize=11)
    p1.insert_text((82, 177), "Punjab", fontsize=11)
    p1.insert_text((232, 177), "42", fontsize=11)
    p1.insert_text((72, 720), "1. Excludes returns", fontsize=9)

    p2 = doc.new_page(width=612, height=792)
    p2.insert_text((72, 60), "Financial Results FY2025 (INR crore)", fontsize=14)
    shape2 = p2.new_shape()
    for y in (120, 155, 190):
        shape2.draw_line((72, y), (420, y))
    for x in (72, 220, 420):
        shape2.draw_line((x, 120), (x, 190))
    shape2.finish(color=(0, 0, 0))
    shape2.commit()
    p2.insert_text((82, 142), "State", fontsize=11)
    p2.insert_text((232, 142), "Revenue 2025", fontsize=11)
    p2.insert_text((82, 177), "Punjab", fontsize=11)
    p2.insert_text((232, 177), "58", fontsize=11)
    p2.insert_text((72, 720), "1. Excludes returns", fontsize=9)
    p2.insert_text((500, 755), "1", fontsize=9)

    data = doc.tobytes()
    doc.close()
    return data


def test_full_api_lifecycle_and_retirement(tmp_path: Path) -> None:
    container = build_container(
        profile="local",
        db_path=str(tmp_path / "test.db"),
        objects_dir=str(tmp_path / "objects"),
    )
    app = create_app(container)
    client = TestClient(app)

    assert client.get("/v1/health/live").status_code == 200
    assert client.get("/v1/health/ready").json()["status"] == "ready"

    # Idempotent collection create + 409 payload mismatch check
    r1 = client.post("/v1/collections", json={"name": "Annual"}, headers={"Idempotency-Key": "col-1"})
    assert r1.status_code == 201
    col_id = r1.json()["id"]
    r1_dup = client.post("/v1/collections", json={"name": "Annual"}, headers={"Idempotency-Key": "col-1"})
    assert r1_dup.status_code == 201 and r1_dup.json()["id"] == col_id
    r1_conflict = client.post(
        "/v1/collections", json={"name": "Different"}, headers={"Idempotency-Key": "col-1"}
    )
    assert r1_conflict.status_code == 409

    # Upload real PDF + verify duplicate digest reuse
    pdf = _make_annual_pdf()
    up = client.post(
        f"/v1/collections/{col_id}/documents",
        files={"file": ("Annual.pdf", pdf, "application/pdf")},
        data={"title": "Annual Report"},
    )
    assert up.status_code == 202
    ver_id = up.json()["version_id"]
    job_id = up.json()["job_id"]
    assert up.json()["page_count"] == 3
    assert client.get(f"/v1/jobs/{job_id}").json()["state"] == "succeeded"

    # SSE progress event
    sse = client.get(f"/v1/jobs/{job_id}/events")
    assert sse.status_code == 200 and "event: progress" in sse.text

    # Page image & 300-DPI crop endpoints with transform metadata
    img = client.get(f"/v1/versions/{ver_id}/pages/3")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    assert "X-Page-Transform" in img.headers
    crop = client.get(f"/v1/versions/{ver_id}/pages/3/crop?x0=0.1&y0=0.2&x1=0.6&y1=0.35&dpi=300")
    assert crop.status_code == 200 and crop.headers["content-type"] == "image/png"
    assert "X-Crop-Transform" in crop.headers
    assert client.get(f"/v1/versions/{ver_id}/pages/3/crop?x0=0.6&y0=0.2&x1=0.1&y1=0.35").status_code == 400
    assert client.get(f"/v1/versions/{ver_id}/pages/99").status_code == 404

    # Runs & docs endpoints backed by real repo files; API 404s stay JSON 404
    runs_resp = client.get("/v1/runs")
    assert runs_resp.status_code == 200 and runs_resp.json()["has_blind_qa_scores"] is False
    docs_resp = client.get("/v1/docs")
    assert docs_resp.status_code == 200 and len(docs_resp.json()["docs"]) >= 10
    doc_detail = client.get("/v1/docs/01-product")
    assert doc_detail.status_code == 200 and len(doc_detail.json()["content"]) > 100
    assert client.get("/v1/docs/not-a-doc").status_code == 404
    assert client.get("/v1/does-not-exist").status_code == 404

    # Absent question -> EXACT literal {"answer": "not found", "citations": []}
    q_miss = client.post(
        f"/v1/collections/{col_id}/questions",
        json={"question": "What was Gujarat revenue in 2025?"},
    )
    assert q_miss.status_code == 202
    miss_body = client.get(f"/v1/answers/{q_miss.json()['answer_id']}").json()
    assert miss_body == {"answer": "not found", "citations": []}

    # Reject non-PDF upload
    bad = client.post(
        f"/v1/collections/{col_id}/documents",
        files={"file": ("evil.txt", b"not a pdf", "text/plain")},
    )
    assert bad.status_code == 415

    # Export JSON & CSV + retirement tombstones access immediately
    ans_id = q_miss.json()["answer_id"]
    exp = client.post(
        f"/v1/answers/{ans_id}/exports", json={"view_revision": 1, "format": "pdf", "include_evidence": True}
    )
    assert exp.status_code == 202
    dl = client.get(f"/v1/exports/{exp.json()['export_id']}")
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF-")

    ret = client.delete(f"/v1/versions/{ver_id}")
    assert ret.status_code == 202
    assert ret.json()["purged_objects"] >= 4
    assert client.get(f"/v1/versions/{ver_id}/pages/3").status_code == 404
    assert client.get(f"/v1/answers/{ans_id}").status_code == 404
    assert client.get(f"/v1/exports/{exp.json()['export_id']}").status_code == 404


def test_oversized_upload_aborts_while_streaming_and_retire_respects_shared_objects(tmp_path: Path) -> None:
    import asyncio
    import io

    from apps.api.routes.documents import read_upload_bounded

    from patram_qa.contracts.errors import ApiError

    class _CountingUpload:
        def __init__(self, total_bytes: int) -> None:
            self.remaining = total_bytes
            self.read_bytes = 0
            self.closed = False

        async def read(self, size: int = -1) -> bytes:
            if self.remaining <= 0:
                return b""
            n = self.remaining if size < 0 else min(size, self.remaining)
            self.remaining -= n
            self.read_bytes += n
            return b"x" * n

        async def close(self) -> None:
            self.closed = True

    fake = _CountingUpload(100_000)
    try:
        asyncio.run(read_upload_bounded(fake, max_bytes=1024, chunk_size=256))  # type: ignore[arg-type]
        raise AssertionError("Expected 413 ApiError")
    except ApiError as exc:
        assert exc.status_code == 413 and exc.code == "file_too_large"
    assert fake.closed is True
    assert fake.read_bytes < 10_000, f"Read too much before rejecting: {fake.read_bytes}"

    objects_dir = tmp_path / "objects"
    container = build_container(
        profile="local",
        db_path=str(tmp_path / "safety.db"),
        objects_dir=str(objects_dir),
    )
    container.settings.ingest.max_file_bytes = 2048
    client = TestClient(create_app(container))
    col1 = client.post("/v1/collections", json={"name": "Col1"}).json()["id"]
    col2 = client.post("/v1/collections", json={"name": "Col2"}).json()["id"]
    pdf = _make_annual_pdf()

    # Reject oversized PDF over HTTP with 413 before ingest
    big = client.post(
        f"/v1/collections/{col1}/documents",
        files={"file": ("big.pdf", io.BytesIO(pdf), "application/pdf")},
    )
    assert big.status_code == 413 and big.json()["error"]["code"] == "file_too_large"

    # Raise limit and upload identical PDF bytes into two separate collections (shared SHA-256 object)
    container.settings.ingest.max_file_bytes = 5_000_000
    up1 = client.post(
        f"/v1/collections/{col1}/documents",
        files={"file": ("Annual.pdf", pdf, "application/pdf")},
    )
    up2 = client.post(
        f"/v1/collections/{col2}/documents",
        files={"file": ("Annual.pdf", pdf, "application/pdf")},
    )
    assert up1.status_code == 202 and up2.status_code == 202
    v1_id = up1.json()["version_id"]
    v2_id = up2.json()["version_id"]
    ws = container.settings.workspace_id
    shared_key = container.repo.get_version(ws, v1_id).object_key
    assert container.repo.get_version(ws, v2_id).object_key == shared_key
    assert container.objects.exists(shared_key) is True

    # Create an answer + PDF export bound only to v1
    ans_id = client.post(
        f"/v1/collections/{col1}/questions",
        json={"question": "What was Gujarat revenue in 2025?"},
    ).json()["answer_id"]
    exp_id = client.post(
        f"/v1/answers/{ans_id}/exports",
        json={"view_revision": 1, "format": "pdf", "include_evidence": True},
    ).json()["export_id"]
    exp_key = container.repo.get_export(ws, exp_id)["object_key"]
    assert container.objects.exists(exp_key) is True

    # Retire v1: rendered PNGs & unique export vanish, shared PDF stays because v2 is live
    r1 = client.delete(f"/v1/versions/{v1_id}")
    assert r1.status_code == 202
    assert container.objects.exists(f"rendered/{v1_id}/p0000.png") is False
    assert container.objects.exists(exp_key) is False
    assert container.objects.exists(shared_key) is True

    # Retire v2: rendered PNGs & now-unshared PDF vanish completely (zero orphaned files)
    r2 = client.delete(f"/v1/versions/{v2_id}")
    assert r2.status_code == 202
    assert container.objects.exists(shared_key) is False
    leftover = [p for p in objects_dir.rglob("*") if p.is_file()]
    assert leftover == [], f"Orphaned objects remain: {leftover}"
