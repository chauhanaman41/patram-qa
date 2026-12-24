"""Authorized page image and high-DPI crop delivery with full-page normalized transform metadata."""

from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.errors import ApiError
from patram_qa.ingest.render import render_crop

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


@router.get("/versions/{version_id}/pages/{page_number}/crop")
def get_page_crop(
    version_id: UUID,
    page_number: int,
    request: Request,
    x0: float = Query(..., ge=0.0, le=1.0),
    y0: float = Query(..., ge=0.0, le=1.0),
    x1: float = Query(..., ge=0.0, le=1.0),
    y1: float = Query(..., ge=0.0, le=1.0),
    dpi: int = Query(default=300, ge=72, le=400),
) -> Response:
    """Render an authorized high-DPI padded crop directly from the stored PDF object bytes."""
    if x1 < x0 or y1 < y0:
        raise ApiError(400, "invalid_crop_box", "Crop box must satisfy x1 >= x0 and y1 >= y0")
    c = request.app.state.container
    ver = c.repo.get_version(c.settings.workspace_id, version_id)
    pdf_index = page_number - 1
    if pdf_index < 0 or pdf_index >= ver.page_count:
        raise ApiError(404, "page_not_found", f"Page {page_number} does not exist in version {version_id}")
    try:
        pdf_bytes = c.objects.get_bytes(ver.object_key)
    except FileNotFoundError as exc:
        raise ApiError(404, "pdf_missing", "Stored PDF bytes not found") from exc
    crop = render_crop(pdf_bytes, pdf_index, NormalizedBox(x0=x0, y0=y0, x1=x1, y1=y1), dpi=dpi)
    meta = {
        "version_id": str(version_id),
        "page": page_number,
        "dpi": crop.dpi,
        "crop_window": crop.crop_window.as_list(),
        "pixel_width": crop.pixel_width,
        "pixel_height": crop.pixel_height,
        "sha256": crop.sha256,
    }
    return Response(content=crop.png_bytes, media_type="image/png", headers={"X-Crop-Transform": json.dumps(meta)})
