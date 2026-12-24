"""Request ID and snapshot header middleware."""

from __future__ import annotations

import uuid

from fastapi import FastAPI, Request


def install_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def attach_request_id(request: Request, call_next):
        req_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = req_id
        snap_id = getattr(request.state, "snapshot_id", None)
        if snap_id:
            response.headers["X-Snapshot-Id"] = str(snap_id)
        return response
