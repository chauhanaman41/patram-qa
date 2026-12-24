"""Collection creation and listing routes."""

from __future__ import annotations

from fastapi import APIRouter, Header, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(tags=["collections"])


class CreateCollectionBody(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    locale: str = "en"


@router.post("/collections", status_code=201)
def create_collection(
    body: CreateCollectionBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict[str, object]:
    c = request.app.state.container
    ws = c.settings.workspace_id
    if idempotency_key:
        cached = c.repo.check_idempotency(ws, idempotency_key, body.model_dump())
        if cached is not None:
            response.status_code = cached[0]
            return cached[1]
    col = c.service.create_collection(body.name, locale=body.locale)
    payload = col.model_dump(mode="json")
    if idempotency_key:
        c.repo.save_idempotency(ws, idempotency_key, body.model_dump(), 201, payload)
    return payload


@router.get("/collections")
def list_collections(request: Request) -> dict[str, object]:
    c = request.app.state.container
    cols = c.repo.list_collections(c.settings.workspace_id)
    return {"collections": [col.model_dump(mode="json") for col in cols]}
