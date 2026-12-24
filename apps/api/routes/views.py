"""100-view descriptor listing and validated ViewPlan switching without recomputing answers."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request

from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.views import ViewRequest
from patram_qa.presentation.rank_views import rank_views, validate_and_build_view_plan

router = APIRouter(tags=["views"])


@router.get("/answers/{answer_id}/views")
def list_answer_views(answer_id: UUID, request: Request) -> dict[str, object]:
    c = request.app.state.container
    ans, _ = c.repo.get_answer(c.settings.workspace_id, answer_id)
    if not ans.dataset_id:
        return {"dataset_id": None, "dataset_digest": None, "descriptors": []}
    ds = c.repo.get_dataset(ans.dataset_id)
    ranked = rank_views(ds, explicit_view_id=ans.view.id if ans.view else None)
    return {
        "dataset_id": ds.id,
        "dataset_digest": ds.digest,
        "rows": ds.rows,
        "active_view": c.repo.get_latest_view_plan(answer_id).model_dump(mode="json")
        if c.repo.get_latest_view_plan(answer_id)
        else None,
        "descriptors": [d.model_dump(mode="json") for d in ranked],
    }


@router.post("/answers/{answer_id}/views")
def switch_answer_view(answer_id: UUID, body: ViewRequest, request: Request) -> dict[str, object]:
    c = request.app.state.container
    ans, _ = c.repo.get_answer(c.settings.workspace_id, answer_id)
    if not ans.dataset_id:
        raise ApiError(422, "no_dataset", "This answer has no tabular dataset to visualize")
    ds = c.repo.get_dataset(ans.dataset_id)
    rev = c.repo.next_view_revision(answer_id)
    plan = validate_and_build_view_plan(
        ds,
        view_id=body.view_id,
        dataset_digest=body.dataset_digest,
        revision=rev,
        parameters=body.parameters,
    )
    c.repo.save_view_plan(answer_id, plan)
    return plan.model_dump(mode="json")
