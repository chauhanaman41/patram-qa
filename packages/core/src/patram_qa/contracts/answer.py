"""Question request, verified answer, citation, and literal missing-answer contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from .common import CanonicalModel, new_uuid, utc_now

MISSING_ANSWER_TEXT = "not found"


class QuestionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    ANSWERED = "answered"
    NOT_FOUND = "not_found"
    CLARIFYING = "clarifying"
    UNAVAILABLE = "unavailable"
    CANCELLED = "cancelled"


class AnswerStatus(StrEnum):
    ANSWERED = "answered"
    NOT_FOUND = "not_found"
    CLARIFYING = "clarifying"
    UNAVAILABLE = "unavailable"


class QuestionRequest(CanonicalModel):
    question: str = Field(min_length=1, max_length=4000)
    version_ids: list[UUID] | None = None
    snapshot_id: UUID | None = None
    response_locale: str | None = None
    requested_view: int | str | None = "auto"
    parameters: dict[str, Any] = Field(default_factory=dict)
    conversation_id: UUID | None = None
    prior_answer_id: UUID | None = None


class FormulaNode(CanonicalModel):
    op: str
    args: list[Any] = Field(default_factory=list)
    value: str | None = None
    unit: str | None = None
    operand_ids: list[str] = Field(default_factory=list)


class Citation(CanonicalModel):
    id: str
    version_id: str
    file: str
    page: int = Field(ge=1)
    folio: str | None = None
    box: list[float] = Field(min_length=4, max_length=4)
    role: str
    quote: str
    region_id: str | None = None
    cell_id: str | None = None
    point_id: str | None = None


class ClaimOutput(CanonicalModel):
    id: str
    text: str
    value: str | None = None
    unit: str | None = None
    exactness: str = "exact"
    formula: FormulaNode | None = None
    citation_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ViewRef(CanonicalModel):
    id: int = Field(ge=1, le=100)
    revision: int = Field(default=1, ge=1)
    dataset_id: str
    mark_ids: list[str] = Field(default_factory=list)
    reason: str = ""


class MissingAnswerResponse(CanonicalModel):
    """Exact absent-evidence contract required across API, CLI, and UI in every locale."""

    answer: Literal["not found"] = "not found"
    citations: list[Citation] = Field(default_factory=list, max_length=0)


def serialize_missing_answer() -> dict[str, Any]:
    """Single server serializer for legitimate abstentions (C16)."""
    return MissingAnswerResponse(answer="not found", citations=[]).model_dump()


class Answer(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    question_id: UUID | None = None
    snapshot_id: str
    trace_id: str = ""
    status: AnswerStatus = AnswerStatus.ANSWERED
    answer: str
    dataset_id: str | None = None
    claims: list[ClaimOutput] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    view: ViewRef | None = None
    locale: str = "en"
    localization_notice: str | None = None
    warnings: list[str] = Field(default_factory=list)
    clarification_choices: list[dict[str, Any]] = Field(default_factory=list)
    reason_code: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    model_revisions: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)

    def to_public_payload(self) -> dict[str, Any]:
        if self.status == AnswerStatus.NOT_FOUND:
            return serialize_missing_answer()
        payload: dict[str, Any] = {
            "status": self.status.value,
            "answer": self.answer,
            "snapshot_id": self.snapshot_id,
            "claims": [c.model_dump(exclude_none=True) for c in self.claims],
            "citations": [c.model_dump(exclude_none=True) for c in self.citations],
        }
        if self.dataset_id:
            payload["dataset_id"] = self.dataset_id
        if self.view:
            payload["view"] = self.view.model_dump()
        if self.localization_notice:
            payload["localization_notice"] = self.localization_notice
        if self.warnings:
            payload["warnings"] = self.warnings
        if self.clarification_choices:
            payload["clarification_choices"] = self.clarification_choices
        if self.reason_code:
            payload["reason_code"] = self.reason_code
        return payload
