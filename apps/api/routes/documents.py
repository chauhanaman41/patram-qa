"""Document upload, listing, and immediate retirement routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, File, Form, Header, Query, Request, Response, UploadFile

from patram_qa.contracts.common import canonical_digest, new_uuid
from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.events import Job, JobStage, JobState, OutboxEvent

router = APIRouter(tags=["documents"])

_UPLOAD_CHUNK_BYTES = 1024 * 1024


async def read_upload_bounded(file: UploadFile, max_bytes: int, *, chunk_size: int = _UPLOAD_CHUNK_BYTES) -> bytes:
    """Stream an upload in fixed chunks and abort with HTTP 413 before buffering oversized payloads."""
    chunks: list[bytes] = []
    total = 0
    step = max(1, min(chunk_size, max_bytes + 1))
    try:
        while True:
            chunk = await file.read(step)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ApiError(413, "file_too_large", f"PDF exceeds limit of {max_bytes} bytes")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        await file.close()


@router.post("/collections/{collection_id}/documents", status_code=202)
async def upload_document(
    collection_id: UUID,
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    issuer: str = Form(default=""),
    revision: str = Form(default="v1"),
    rights: str = Form(default="owner_local"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, object]:
    c = request.app.state.container
    ws = c.settings.workspace_id
    pdf_bytes = await read_upload_bounded(file, c.settings.ingest.max_file_bytes)
    idem_payload = {
        "collection_id": str(collection_id),
        "digest": canonical_digest(pdf_bytes),
        "title": title or file.filename,
        "revision": revision,
    }
    if idempotency_key:
        cached = c.repo.check_idempotency(ws, idempotency_key, idem_payload)
        if cached is not None:
            response.status_code = cached[0]
            return cached[1]

    out = c.service.ingest_pdf(
        collection_id,
        pdf_bytes,
        file.filename or "document.pdf",
        title=title,
        issuer=issuer,
        revision_label=revision,
        rights=rights,
    )
    job = Job(
        workspace_id=ws,
        collection_id=collection_id,
        idempotency_key=idempotency_key or str(new_uuid()),
        input_digest=out.version.source_digest,
        stage=JobStage.ACTIVATE.value,
        state=JobState.SUCCEEDED,
        completed=out.page_count,
        total=out.page_count,
        result_ref=str(out.version.id),
    )
    ev = OutboxEvent(
        event_key=f"ingest:{job.id}",
        event_type="document.ingested",
        payload={"version_id": str(out.version.id), "snapshot_id": str(out.snapshot.id)},
    )
    c.repo.create_job_with_outbox(job, ev)
    request.state.snapshot_id = out.snapshot.id
    payload = {
        "job_id": str(job.id),
        "version_id": str(out.version.id),
        "snapshot_id": str(out.snapshot.id),
        "digest": out.version.source_digest,
        "status": out.version.status.value,
        "page_count": out.page_count,
        "claim_count": out.claim_count,
        "warnings": out.warnings,
    }
    if idempotency_key:
        c.repo.save_idempotency(ws, idempotency_key, idem_payload, 202, payload)
    return payload


@router.get("/collections/{collection_id}/documents")
def list_documents(
    collection_id: UUID,
    request: Request,
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    c = request.app.state.container
    ws = c.settings.workspace_id
    col = c.repo.get_collection(ws, collection_id)
    vers = c.repo.list_versions(ws, collection_id)
    page_slice = vers[cursor : cursor + limit]
    request.state.snapshot_id = col.active_snapshot_id
    return {
        "snapshot_id": str(col.active_snapshot_id) if col.active_snapshot_id else None,
        "versions": [v.model_dump(mode="json") for v in page_slice],
        "next_cursor": cursor + limit if cursor + limit < len(vers) else None,
        "total": len(vers),
    }


@router.delete("/versions/{version_id}", status_code=202)
def retire_document_version(version_id: UUID, request: Request) -> dict[str, object]:
    c = request.app.state.container
    ver, purge_keys = c.repo.retire_version_with_purge_plan(c.settings.workspace_id, version_id)
    purged = sum(1 for key in purge_keys if c.objects.delete(key))
    return {
        "version_id": str(ver.id),
        "status": ver.status.value,
        "retired_at": ver.retired_at.isoformat() if ver.retired_at else None,
        "purged_objects": purged,
    }
