"""Document, collection, version, snapshot, and page records."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field, field_validator

from .common import CanonicalModel, Sha256Hex, new_uuid, utc_now


class VersionStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    ACTIVE = "active"
    PARTIAL = "partial"
    FAILED = "failed"
    SUPERSEDED = "superseded"
    RETIRED = "retired"


class SnapshotState(StrEnum):
    BUILDING = "building"
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    RETIRED = "retired"


class Collection(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    workspace_id: UUID
    name: str = Field(min_length=1, max_length=200)
    locale: str = "en"
    active_snapshot_id: UUID | None = None
    revision: int = Field(default=1, ge=1)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Snapshot(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    workspace_id: UUID
    collection_id: UUID
    version_ids: list[UUID] = Field(default_factory=list)
    index_generation: int = Field(default=1, ge=1)
    model_digest: str = "none"
    config_digest: str = "none"
    state: SnapshotState = SnapshotState.BUILDING
    coverage: dict[str, Any] = Field(default_factory=dict)
    revision: int = Field(default=1, ge=1)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("version_ids")
    @classmethod
    def sort_unique_versions(cls, v: list[UUID]) -> list[UUID]:
        return sorted(set(v), key=str)


class Document(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    workspace_id: UUID
    collection_id: UUID
    title: str = Field(min_length=1, max_length=500)
    issuer: str = ""
    aliases: list[str] = Field(default_factory=list)
    revision: int = Field(default=1, ge=1)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Version(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    workspace_id: UUID
    collection_id: UUID
    document_id: UUID
    source_digest: Sha256Hex
    object_key: str
    filename: str
    revision_label: str = "v1"
    supersedes_id: UUID | None = None
    publication_date: date | None = None
    page_count: int = Field(default=0, ge=0)
    rights: str = "owner_local"
    status: VersionStatus = VersionStatus.QUEUED
    error_code: str | None = None
    failed_pages: list[int] = Field(default_factory=list)
    revision: int = Field(default=1, ge=1)
    retired_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Page(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    version_id: UUID
    pdf_index: int = Field(ge=0)  # zero-based internally; external API exposes page = pdf_index + 1
    folio: str | None = None
    cropbox: tuple[float, float, float, float]
    mediabox: tuple[float, float, float, float]
    rotation: int = Field(default=0)
    width_pt: float = Field(gt=0.0)
    height_pt: float = Field(gt=0.0)
    render_sha: str = ""
    transform: dict[str, Any] = Field(default_factory=dict)
    status: str = "ok"
    error_code: str | None = None
    is_blank: bool = False

    @field_validator("rotation")
    @classmethod
    def check_rotation(cls, v: int) -> int:
        if v % 360 not in (0, 90, 180, 270):
            raise ValueError(f"Unsupported PDF rotation: {v}")
        return v % 360

    @property
    def page_number(self) -> int:
        return self.pdf_index + 1
