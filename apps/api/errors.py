"""API error handlers ensuring zero stack traces leak."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from patram_qa.contracts.errors import ApiError, ErrorBody, ErrorDetail


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        body = exc.to_body()
        if not body["error"]["trace_id"]:
            body["error"]["trace_id"] = getattr(request.state, "request_id", "")
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        req_id = getattr(request.state, "request_id", "")
        body = ErrorBody(
            error=ErrorDetail(
                code="internal_error",
                message="An unexpected internal error occurred",
                retryable=False,
                trace_id=req_id,
            )
        ).model_dump()
        return JSONResponse(status_code=500, content=body)
