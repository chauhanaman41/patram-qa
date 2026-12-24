"""Answer retrieval and ordered evidence inspection routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from patram_qa.contracts.answer import AnswerStatus

router = APIRouter(tags=["answers"])


@router.get("/answers/{answer_id}")
def get_answer(answer_id: UUID, request: Request) -> JSONResponse:
    c = request.app.state.container
    ans, _ = c.repo.get_answer(c.settings.workspace_id, answer_id)
    request.state.snapshot_id = ans.snapshot_id
    payload = ans.to_public_payload()
    if ans.status == AnswerStatus.CLARIFYING:
        return JSONResponse(status_code=409, content=payload, headers={"X-Snapshot-Id": ans.snapshot_id})
    if ans.status == AnswerStatus.UNAVAILABLE:
        return JSONResponse(status_code=503, content=payload, headers={"X-Snapshot-Id": ans.snapshot_id})
    return JSONResponse(status_code=200, content=payload, headers={"X-Snapshot-Id": ans.snapshot_id})


@router.get("/answers/{answer_id}/evidence")
def get_answer_evidence(
    answer_id: UUID,
    request: Request,
    claim_id: str | None = Query(default=None),
    mark_id: str | None = Query(default=None),
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    c = request.app.state.container
    ans, _ = c.repo.get_answer(c.settings.workspace_id, answer_id)
    request.state.snapshot_id = ans.snapshot_id
    allowed_cids: set[str] | None = None
    if claim_id:
        match = next((cl for cl in ans.claims if cl.id == claim_id), None)
        allowed_cids = set(match.citation_ids) if match else set()
    elif mark_id:
        vplan = c.repo.get_latest_view_plan(answer_id)
        if vplan:
            m = next((mk for mk in vplan.marks if mk.id == mark_id), None)
            if m:
                allowed_cids = {
                    cid for cl in ans.claims if cl.id in set(m.claim_ids) for cid in cl.citation_ids
                }
    cits = [cit for cit in ans.citations if allowed_cids is None or cit.id in allowed_cids]
    sliced = cits[cursor : cursor + limit]
    return {
        "snapshot_id": ans.snapshot_id,
        "claims": [
            cl.model_dump(exclude_none=True) for cl in ans.claims if claim_id is None or cl.id == claim_id
        ],
        "anchors": [cit.model_dump(exclude_none=True) for cit in sliced],
        "next_cursor": cursor + limit if cursor + limit < len(cits) else None,
    }
