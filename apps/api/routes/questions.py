"""Question submission route creating a pinned-snapshot verified answer."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Header, Request, Response

from patram_qa.contracts.answer import QuestionRequest
from patram_qa.contracts.common import new_uuid
from patram_qa.contracts.events import Job, JobStage, JobState, OutboxEvent

router = APIRouter(tags=["questions"])


@router.post("/collections/{collection_id}/questions", status_code=202)
def submit_question(
    collection_id: UUID,
    body: QuestionRequest,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, object]:
    c = request.app.state.container
    ws = c.settings.workspace_id
    idem_payload = {"collection_id": str(collection_id), **body.model_dump(mode="json")}
    if idempotency_key:
        cached = c.repo.check_idempotency(ws, idempotency_key, idem_payload)
        if cached is not None:
            response.status_code = cached[0]
            return cached[1]

    trace_id = getattr(request.state, "request_id", str(new_uuid()))
    ans = c.service.answer_question(
        collection_id,
        body.question,
        version_ids=body.version_ids,
        snapshot_id=body.snapshot_id,
        response_locale=body.response_locale,
        requested_view=body.requested_view,
        parameters=body.parameters,
        prior_answer_id=str(body.prior_answer_id) if body.prior_answer_id else None,
        trace_id=trace_id,
    )
    job = Job(
        workspace_id=ws,
        collection_id=collection_id,
        idempotency_key=idempotency_key or str(new_uuid()),
        input_digest=trace_id,
        stage=JobStage.QUESTION.value,
        state=JobState.SUCCEEDED,
        completed=1,
        total=1,
        result_ref=str(ans.id),
    )
    ev = OutboxEvent(
        event_key=f"question:{job.id}",
        event_type="question.answered",
        payload={"answer_id": str(ans.id), "status": ans.status.value},
    )
    c.repo.create_job_with_outbox(job, ev)
    request.state.snapshot_id = ans.snapshot_id
    payload = {
        "job_id": str(job.id),
        "answer_id": str(ans.id),
        "trace_id": ans.trace_id,
        "snapshot_id": ans.snapshot_id,
    }
    if idempotency_key:
        c.repo.save_idempotency(ws, idempotency_key, idem_payload, 202, payload)
    return payload
