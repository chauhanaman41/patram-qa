"""Authorized page image and crop delivery with full-page normalized transform metadata."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response

from patram_qa.contracts.errors import ApiError

router = APIRouter(tags=["sources"])


@router.get("/versions/{version_id}/pages/{page_number}")
def get_page_image(
    version_id: UUID,
    page_number: int,
    request: Request,
    scale: float = Query(default=1.0, gt=0.1, le=4.0),
) -> Response:
    c = request.app.state.container
    c.repo.get_version(c.settings.workspace_id, version_id)  # enforces retirement & workspace scope
    pages = c.repo.get_pages(version_id)
    pdf_index = page_number - 1
    page = next((p for p in pages if p.pdf_index == pdf_index), None)
    if page is None:
        raise ApiError(404, "page_not_found", f"Page {page_number} does not exist in version {version_id}")
    key = f"rendered/{version_id}/p{pdf_index:04d}.png"
    try:
        png = c.objects.get_bytes(key)
    except FileNotFoundError as exc:
        raise ApiError(404, "render_missing", f"Rendered image for page {page_number} not found") from exc
    meta = {
        "version_id": str(version_id),
        "page": page_number,
        "folio": page.folio,
        "rotation": page.rotation,
        "transform": page.transform,
        "scale": scale,
    }
    return Response(content=png, media_type="image/png", headers={"X-Page-Transform": json.dumps(meta)})
