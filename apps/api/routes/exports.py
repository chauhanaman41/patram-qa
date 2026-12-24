"""Access-rechecked export creation and streaming download routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import Response

from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.views import ExportRequest
from patram_qa.presentation.export import export_answer_csv, export_answer_json, export_answer_pdf

router = APIRouter(tags=["exports"])


@router.post("/answers/{answer_id}/exports", status_code=202)
def create_export(answer_id: UUID, body: ExportRequest, request: Request) -> dict[str, object]:
    c = request.app.state.container
    ws = c.settings.workspace_id
    ans, version_ids = c.repo.get_answer(ws, answer_id)
    ds = c.repo.get_dataset(ans.dataset_id) if ans.dataset_id else None
    vp = c.repo.get_latest_view_plan(answer_id)
    if body.format == "csv":
        data = export_answer_csv(ans, ds)
        ctype, ext = "text/csv; charset=utf-8", "csv"
    elif body.format == "json":
        data = export_answer_json(ans, ds, vp)
        ctype, ext = "application/json", "json"
    elif body.format == "pdf":
        data = export_answer_pdf(ans)
        ctype, ext = "application/pdf", "pdf"
    else:
        raise ApiError(
            422,
            "unsupported_server_export_format",
            f"Format '{body.format}' is exported directly from the rendered SVG/Canvas client",
        )
    obj_key, _ = c.objects.put_immutable(data, ext=ext)
    filename = f"patram-answer-{str(answer_id)[:8]}.{ext}"
    export_id = c.repo.save_export(ws, answer_id, version_ids, body.format, ctype, filename, obj_key)
    return {
        "export_id": export_id,
        "status": "ready",
        "format": body.format,
        "content_type": ctype,
        "filename": filename,
    }


@router.get("/exports/{export_id}")
def download_export(export_id: str, request: Request) -> Response:
    c = request.app.state.container
    rec = c.repo.get_export(c.settings.workspace_id, export_id)
    data = c.objects.get_bytes(rec["object_key"])
    return Response(
        content=data,
        media_type=rec["content_type"],
        headers={"Content-Disposition": f'attachment; filename="{rec["filename"]}"'},
    )
