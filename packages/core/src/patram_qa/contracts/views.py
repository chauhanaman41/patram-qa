"""Typed visualization dataset, registry descriptor, mark provenance, and ViewPlan contracts."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import Field

from .common import CanonicalModel, canonical_digest


class FieldType(StrEnum):
    CATEGORY = "category"
    ORDINAL = "ordinal"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DURATION = "duration"
    TIMESTAMP = "timestamp"
    INTERVAL = "interval"
    TEXT = "text"
    LOCATION = "location"
    POLYGON = "polygon"
    NODE = "node"
    EDGE = "edge"
    PARENT = "parent"
    EVENT = "event"
    QUANTILE = "quantile"
    RELATION = "relation"


class FieldRole(StrEnum):
    DIMENSION = "dimension"
    MEASURE = "measure"
    TIME = "time"
    ENTITY = "entity"
    GROUP = "group"
    SERIES = "series"
    SOURCE = "source"
    TARGET = "target"
    WEIGHT = "weight"
    PARENT = "parent"
    LAT = "lat"
    LON = "lon"
    GEO_CODE = "geo_code"
    GEOMETRY = "geometry"
    TEXT = "text"
    ID = "id"
    STATUS = "status"
    ROLE = "role"
    START = "start"
    END = "end"
    LOW = "low"
    HIGH = "high"
    OPEN = "open"
    CLOSE = "close"
    ORDER = "order"


class DatasetField(CanonicalModel):
    key: str
    semantic_type: FieldType
    role: FieldRole
    unit: str | None = None
    scale: str = "linear"
    nullable: bool = True
    aggregation_policy: str = "none"
    precision: int | None = None
    ordering: list[str] = Field(default_factory=list)
    description: str = ""
    origin: str = "evidence"


class TransformStep(CanonicalModel):
    op: str
    params: dict[str, Any] = Field(default_factory=dict)


class Dataset(CanonicalModel):
    id: str
    digest: str = ""
    grain: str = "record"
    coverage: dict[str, Any] = Field(default_factory=dict)
    source_scope: dict[str, Any] = Field(default_factory=dict)
    row_count: int = Field(ge=0)
    fields: list[DatasetField] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_claim_ids: dict[str, list[str]] = Field(default_factory=dict)
    user_parameters: dict[str, Any] = Field(default_factory=dict)
    lineage: list[TransformStep] = Field(default_factory=list)

    def compute_digest(self) -> str:
        return canonical_digest(
            {
                "grain": self.grain,
                "fields": [f.model_dump() for f in self.fields],
                "rows": self.rows,
                "user_parameters": self.user_parameters,
                "lineage": [s.model_dump() for s in self.lineage],
            }
        )


class Mark(CanonicalModel):
    id: str
    role: str
    row_ids: list[str] = Field(default_factory=list)
    claim_ids: list[str] = Field(default_factory=list)
    operand_ids: list[str] = Field(default_factory=list)
    membership_query: dict[str, Any] | None = None
    value: Any = None
    label: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


class ViewDescriptor(CanonicalModel):
    id: int = Field(ge=1, le=100)
    name: str
    family: str
    renderer: str
    aliases: list[str] = Field(default_factory=list)
    intents: list[str] = Field(default_factory=list)
    required_roles: list[str] = Field(default_factory=list)
    required_types: list[str] = Field(default_factory=list)
    min_rows: int = Field(default=1, ge=0)
    max_rows: int | None = None
    restricted_complex: bool = False
    eligible: bool = False
    missing_fields: list[str] = Field(default_factory=list)
    score: float = 0.0
    reasons: list[str] = Field(default_factory=list)
    export_formats: list[str] = Field(default_factory=lambda: ["svg", "png", "csv", "json", "pdf"])


class ViewPlan(CanonicalModel):
    id: int = Field(ge=1, le=100)
    revision: int = Field(default=1, ge=1)
    dataset_id: str
    dataset_digest: str
    renderer: str
    bindings: dict[str, Any] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)
    transforms: list[dict[str, Any]] = Field(default_factory=list)
    derived_data: dict[str, Any] = Field(default_factory=dict)
    marks: list[Mark] = Field(default_factory=list)
    summary: str = ""
    warnings: list[str] = Field(default_factory=list)
    reason: str = ""


class ViewRequest(CanonicalModel):
    view_id: int = Field(ge=1, le=100)
    dataset_digest: str
    encodings: dict[str, str] = Field(default_factory=dict)
    filters: list[dict[str, Any]] = Field(default_factory=list)
    sort: dict[str, Any] | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class ExportRequest(CanonicalModel):
    view_revision: int = Field(default=1, ge=1)
    format: str = Field(pattern=r"^(csv|json|svg|png|pdf)$")
    include_evidence: bool = True


class ExportResponse(CanonicalModel):
    export_id: str
    status: str
    format: str
    content_type: str
    filename: str
