"""Idempotent worker task entrypoints wrapping domain PatramService."""

from __future__ import annotations

from uuid import UUID

from patram_qa.pipeline import PatramService


def run_ingest_task(
    service: PatramService, collection_id: str, object_key: str, filename: str
) -> dict[str, object]:
    pdf_bytes = service.objects.get_bytes(object_key)
    out = service.ingest_pdf(UUID(collection_id), pdf_bytes, filename)
    return {"version_id": str(out.version.id), "snapshot_id": str(out.snapshot.id), "pages": out.page_count}
