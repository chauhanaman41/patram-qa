"""Job state, SSE progress streaming (Last-Event-ID), retry, and cancellation routes."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Header, Request
from fastapi.responses import StreamingResponse

from patram_qa.contracts.events import JobState

router = APIRouter(tags=["jobs"])


@router.get("/jobs/{job_id}")
def get_job(job_id: UUID, request: Request) -> dict[str, object]:
    c = request.app.state.container
    job = c.repo.get_job(c.settings.workspace_id, job_id)
    return job.model_dump(mode="json")


@router.get("/jobs/{job_id}/events")
def job_events(
    job_id: UUID,
    request: Request,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    c = request.app.state.container
    job = c.repo.get_job(c.settings.workspace_id, job_id)

    def _stream():
        ev_id = str(job.revision)
        if last_event_id != ev_id:
            data = json.dumps(
                {
                    "stage": job.stage,
                    "state": job.state.value,
                    "completed": job.completed,
                    "total": job.total,
                    "retryable": job.retryable,
                    "error": job.error_code,
                }
            )
            yield f"id: {ev_id}\nevent: progress\ndata: {data}\n\n"

    return StreamingResponse(_stream(), media_type="text/event-stream")


@router.post("/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: UUID, request: Request) -> dict[str, object]:
    c = request.app.state.container
    job = c.repo.get_job(c.settings.workspace_id, job_id)
    updated = c.repo.update_job(
        job.model_copy(update={"state": JobState.QUEUED, "error_code": None, "error_message": None})
    )
    return updated.model_dump(mode="json")


@router.post("/jobs/{job_id}/cancel", status_code=202)
def cancel_job(job_id: UUID, request: Request) -> dict[str, object]:
    c = request.app.state.container
    job = c.repo.get_job(c.settings.workspace_id, job_id)
    updated = c.repo.update_job(job.model_copy(update={"state": JobState.CANCELLED}))
    return updated.model_dump(mode="json")
