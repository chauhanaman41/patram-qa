from pathlib import Path

import pytest
from apps.api.dependencies import build_container
from scripts.seed_public_demo import seed_demo
from training.train import checked_examples

from patram_qa.contracts.errors import ApiError


def test_snapshot_pinning_and_operand_coverage(tmp_path: Path) -> None:
    container = build_container(db_path=str(tmp_path / "db"), objects_dir=str(tmp_path / "objects"))
    svc = container.service
    col = svc.create_collection("annual")
    a = svc.ingest_pdf(col.id, seed_demo(tmp_path).read_bytes(), "a.pdf")
    assert a.snapshot.coverage["page_count"] == 3
    before = svc.repo.get_chunks_for_snapshot(a.snapshot.id)
    assert svc.reindex(col.id)["snapshot_id"] == str(a.snapshot.id)
    assert svc.reindex(col.id, swap=True)["snapshot_id"] != str(a.snapshot.id)
    with pytest.raises(ApiError):
        svc.repo.activate_snapshot_atomic(
            svc.settings.workspace_id, col.id, a.snapshot.id, expected_revision=col.revision
        )
    assert svc.answer_question(col.id, "Punjab revenue FY2025").claims[0].value == "58"
    import pymupdf

    with pymupdf.open() as other:
        other.new_page().insert_text((70, 80), "Additional document.")
        b = svc.ingest_pdf(col.id, other.tobytes(), "b.pdf")
    assert len(svc.repo.get_chunks_for_snapshot(a.snapshot.id)) == len(before) > 0
    assert len(svc.repo.get_chunks_for_snapshot(b.snapshot.id)) > len(before)
    with pytest.raises(ApiError):
        svc.answer_question(col.id, "Revenue", snapshot_id=a.snapshot.id, version_ids=[b.version.id])
    with pytest.raises(ApiError):
        svc.answer_question(svc.create_collection("other").id, "Revenue", snapshot_id=a.snapshot.id)
    assert svc.answer_question(col.id, "Punjab revenue FY2025 and FY2027").answer == "not found"
    assert svc.answer_question(col.id, "What is the capital of France?").answer == "not found"
    assert svc.answer_question(col.id, "Total Punjab revenue FY2024 and FY2025").claims[0].value == "100"
    assert svc.answer_question(col.id, "Highest Punjab revenue").claims[0].value == "58"
    assert (
        svc.answer_question(col.id, "Punjab revenue FY2025", snapshot_id=a.snapshot.id).claims[0].value
        == "58"
    )


def test_reject_unreviewed_training(tmp_path: Path) -> None:
    path = tmp_path / "data.jsonl"
    path.write_text("{}")
    with pytest.raises(ValueError):
        checked_examples(path)


def test_search_variants_protect_answer_and_scope(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from patram_qa.contracts.query import QueryPlan
    from patram_qa.language.glossary import default_glossary
    from patram_qa.language.translate import IndicPivotTranslator, TranslationResult
    from patram_qa.reasoning.plan import QwenPlanner

    tr = IndicPivotTranslator(default_glossary())
    monkeypatch.setattr(
        tr.engine, "translate", lambda *args: TranslationResult("wrong 2026", "hi", "en", "test", False)
    )
    original = "पंजाब का राजस्व 2025 में कितना था?"
    variants = tr.build_search_variants(original)
    assert variants[0] == original and "wrong 2026" not in variants
    assert tr.localize_answer("not found", "hi").text == "not found"
    monkeypatch.setenv("PATRAM_QWEN", "1")
    monkeypatch.setattr(QwenPlanner, "plan", lambda self, q: QueryPlan(entities=["Punjab"], metric="revenue"))
    c = build_container(db_path=str(tmp_path / "db"), objects_dir=str(tmp_path / "objects"))
    try:
        col = c.service.create_collection("report")
        c.service.ingest_pdf(col.id, seed_demo(tmp_path).read_bytes(), "demo.pdf")
        assert c.service.answer_question(col.id, "What was Gujarat revenue in FY2025?").answer == "not found"
    finally:
        c.repo.close()


def test_health_and_redaction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from apps.api.main import create_app
    from fastapi.testclient import TestClient

    monkeypatch.setenv("PATRAM_READER", "local")
    monkeypatch.setenv("MODEL_ROOT", str(tmp_path / "missing"))
    monkeypatch.setenv("REDIS_URL", "redis://username:example@localhost")
    c = build_container(db_path=str(tmp_path / "db"), objects_dir=str(tmp_path / "objects"))
    try:
        assert "example@" not in str(c.settings.redacted_dict())
        with TestClient(create_app(c)) as client:
            response = client.get("/v1/health/ready")
            assert response.status_code == 503 and response.json()["status"] == "missing_weights"
    finally:
        c.repo.close()
