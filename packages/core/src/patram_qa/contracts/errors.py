"""Structured error contract and HTTP status mapping."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from .common import CanonicalModel


class ErrorDetail(CanonicalModel):
    code: str
    message: str
    retryable: bool = False
    fields: dict[str, Any] = Field(default_factory=dict)
    trace_id: str = ""


class ErrorBody(CanonicalModel):
    error: ErrorDetail


class ApiError(Exception):
    """Domain/service error mapped cleanly to HTTP v1 status codes."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        fields: dict[str, Any] | None = None,
        trace_id: str = "",
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retryable = retryable
        self.fields = fields or {}
        self.trace_id = trace_id

    def to_body(self) -> dict[str, Any]:
        return ErrorBody(
            error=ErrorDetail(
                code=self.code,
                message=self.message,
                retryable=self.retryable,
                fields=self.fields,
                trace_id=self.trace_id,
            )
        ).model_dump()


class ToolUnavailableError(ApiError):
    """Raised when an external model, binary (e.g. Tesseract), or service is unavailable."""

    def __init__(self, code: str, message: str, *, fields: dict[str, Any] | None = None) -> None:
        super().__init__(503, code, message, retryable=True, fields=fields)
