"""Jobs, transaction outbox, stage traces, and evaluation run records."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from .common import CanonicalModel, new_uuid, utc_now

INGEST_STAGES = [
    "validate",
    "render",
    "layout",
    "read",
    "reconcile",
    "project",
    "index",
    "verify",
    "activate",
]


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    RETRY_WAIT = "retry_wait"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobStage(StrEnum):
    VALIDATE = "validate"
    RENDER = "render"
    LAYOUT = "layout"
    READ = "read"
    RECONCILE = "reconcile"
    PROJECT = "project"
    INDEX = "index"
    VERIFY = "verify"
    ACTIVATE = "activate"
    QUESTION = "question"
    EXPORT = "export"
    RETIRE = "retire"
    REINDEX = "reindex"


class Job(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    workspace_id: UUID
    collection_id: UUID | None = None
    idempotency_key: str
    input_digest: str
    stage: str = JobStage.VALIDATE.value
    state: JobState = JobState.QUEUED
    attempts: int = Field(default=0, ge=0)
    heartbeat: datetime = Field(default_factory=utc_now)
    completed: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)
    retryable: bool = True
    error_code: str | None = None
    error_message: str | None = None
    result_ref: str | None = None
    revision: int = Field(default=1, ge=1)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class OutboxEvent(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    event_key: str
    event_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
    sent_at: datetime | None = None


class StageTraceEvent(CanonicalModel):
    trace_id: str
    event_id: str = Field(default_factory=lambda: str(new_uuid()))
    parent_event_id: str | None = None
    stage: str
    attempt: int = Field(default=1, ge=1)
    input_digest: str = ""
    output_digest: str = ""
    snapshot_id: str = ""
    model_revision: str = ""
    prompt_revision: str = ""
    provider: str = ""
    candidates_before: list[str] = Field(default_factory=list)
    candidates_after: list[str] = Field(default_factory=list)
    score_components: dict[str, float] = Field(default_factory=dict)
    dependency_ids: list[str] = Field(default_factory=list)
    tokens_used: int = 0
    gate_threshold: float | None = None
    decision: str = ""
    reason: str = ""
    latency_ms: float = 0.0
    is_rescue: bool = False
    created_at: datetime = Field(default_factory=utc_now)


class RunRecord(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    code_digest: str
    data_manifest: str
    split: str
    environment: dict[str, Any] = Field(default_factory=dict)
    prompt_revisions: dict[str, str] = Field(default_factory=dict)
    config_hash: str
    seeds: dict[str, int] = Field(default_factory=dict)
    timings: dict[str, float] = Field(default_factory=dict)
    prediction_digest: str = ""
    metric_artifacts: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
