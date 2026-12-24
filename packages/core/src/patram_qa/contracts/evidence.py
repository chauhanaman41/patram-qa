"""Immutable evidence graph records: regions, cells, charts, values, claims, anchors, edges, chunks."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from .common import CanonicalModel, DecimalStr, Polygon, new_uuid


class RegionKind(StrEnum):
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST_ITEM = "list_item"
    HEADER = "header"
    FOOTER = "footer"
    TABLE = "table"
    FIGURE = "figure"
    CHART = "chart"
    CAPTION = "caption"
    LEGEND = "legend"
    NOTE = "note"
    FOOTNOTE = "footnote"
    EQUATION = "equation"
    UNKNOWN = "unknown"


class ValueKind(StrEnum):
    NUMBER = "number"
    PERCENT = "percent"
    PERCENTAGE_POINTS = "percentage_points"
    CURRENCY = "currency"
    RANGE = "range"
    INEQUALITY = "inequality"
    TEXT = "text"
    MISSING = "missing"
    DATE = "date"
    BOOLEAN = "boolean"


class PointExactness(StrEnum):
    EXACT = "exact"
    ESTIMATED = "estimated"
    UNREADABLE = "unreadable"


class ClaimStatus(StrEnum):
    PROPOSED = "proposed"
    SUPPORTED = "supported"
    DISPUTED = "disputed"
    UNREADABLE = "unreadable"


class AnchorRole(StrEnum):
    VALUE = "value"
    HEADER = "header"
    UNIT = "unit"
    TITLE = "title"
    AXIS = "axis"
    LEGEND = "legend"
    FOOTNOTE = "footnote"
    OPERAND = "operand"
    TEXT = "text"
    CAPTION = "caption"
    EXCEPTION = "exception"


class EdgeRelation(StrEnum):
    CONTAINS = "contains"
    FOLLOWS = "follows"
    CONTINUES = "continues"
    QUALIFIES = "qualifies"
    DEFINES = "defines"
    REPORTS_TO = "reports_to"
    TRANSITIONS_TO = "transitions_to"
    DERIVED_FROM = "derived_from"
    CONTRADICTS = "contradicts"


class Region(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    page_id: UUID
    kind: RegionKind
    parent_id: UUID | None = None
    order_index: int = Field(ge=0)
    polygon: Polygon
    pixel_transform: dict[str, Any] = Field(default_factory=dict)
    raw_text: str = ""
    language: str = "en"
    source_task: str = "native_page"
    raw_object_key: str = ""
    geometry_provider: str = "native"
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    review_status: str = "auto"
    extraction_revision: int = Field(default=1, ge=1)
    is_repeated_furniture: bool = False
    is_unique_qualifier: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class Value(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    kind: ValueKind
    raw_string: str
    decimal_string: DecimalStr | None = None
    low_decimal: DecimalStr | None = None
    high_decimal: DecimalStr | None = None
    currency: str | None = None
    unit: str | None = None
    multiplier: DecimalStr = "1"
    period_start: date | None = None
    period_end: date | None = None
    fiscal_label: str | None = None
    timezone: str | None = None
    precision: int | None = Field(default=None, ge=0)
    missing_reason: str | None = None
    exactness: PointExactness = PointExactness.EXACT


class Cell(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    table_region_id: UUID
    row0: int = Field(ge=0)
    col0: int = Field(ge=0)
    rowspan: int = Field(default=1, ge=1)
    colspan: int = Field(default=1, ge=1)
    is_header: bool = False
    is_subtotal: bool = False
    header_path_ids: list[UUID] = Field(default_factory=list)
    unit_region_id: UUID | None = None
    nested_region_id: UUID | None = None
    note_region_ids: list[UUID] = Field(default_factory=list)
    raw_value: str = ""
    value_id: UUID | None = None
    polygon: Polygon


class Series(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    chart_region_id: UUID
    legend_id: UUID | None = None
    axis_id: str = "y_left"
    scale: str = "linear"
    marker: str = "dot"
    color: str = "#0072B2"
    label: str
    unit: str | None = None
    multiplier: DecimalStr = "1"


class Point(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    series_id: UUID
    x: str
    y_value_id: UUID | None = None
    exactness: PointExactness = PointExactness.EXACT
    low: DecimalStr | None = None
    high: DecimalStr | None = None
    label_region_id: UUID | None = None
    polygon: Polygon


class Anchor(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    version_id: UUID
    page_id: UUID
    page_number: int = Field(ge=1)
    folio: str | None = None
    region_id: UUID
    cell_id: UUID | None = None
    point_id: UUID | None = None
    quote: str | None = None
    offsets: tuple[int, int] | None = None
    polygon: Polygon
    extraction_revision: int = Field(default=1, ge=1)
    role: AnchorRole = AnchorRole.VALUE

    @field_validator("offsets")
    @classmethod
    def check_offsets(cls, v: tuple[int, int] | None) -> tuple[int, int] | None:
        if v is not None and (v[0] < 0 or v[1] < v[0]):
            raise ValueError(f"Invalid quote offsets: {v}")
        return v


class Claim(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    subject_id: str
    predicate: str
    value_id: UUID | None = None
    text: str = ""
    qualifiers: list[str] = Field(default_factory=list)
    scope: dict[str, Any] = Field(default_factory=dict)
    status: ClaimStatus = ClaimStatus.PROPOSED
    verifier_revision: str = "unverified"
    primary_region_id: UUID
    anchor_ids: list[UUID] = Field(default_factory=list)
    anchor_roles: dict[str, AnchorRole] = Field(default_factory=dict)
    is_subtotal: bool = False

    @model_validator(mode="after")
    def supported_requires_anchor(self) -> Claim:
        if self.status == ClaimStatus.SUPPORTED:
            if not self.anchor_ids:
                raise ValueError("Supported claim must have at least one anchor")
            roles = set(self.anchor_roles.values())
            if roles and not (roles & {AnchorRole.VALUE, AnchorRole.TEXT, AnchorRole.OPERAND}):
                raise ValueError("Supported claim must include at least one value, text, or operand anchor")
        return self


class Edge(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    from_kind: str
    from_id: UUID
    relation: EdgeRelation
    to_kind: str
    to_id: UUID
    proof_anchor_ids: list[UUID] = Field(default_factory=list)


class Chunk(CanonicalModel):
    id: UUID = Field(default_factory=new_uuid)
    snapshot_id: UUID
    version_id: UUID
    page_index: int = Field(ge=0)
    parent_id: UUID | None = None
    region_ids: list[UUID] = Field(default_factory=list)
    claim_ids: list[UUID] = Field(default_factory=list)
    dependency_chunk_ids: list[UUID] = Field(default_factory=list)
    kind: str = "paragraph"
    language: str = "en"
    title: str = ""
    header_path: str = ""
    entity_aliases: list[str] = Field(default_factory=list)
    exact_codes: list[str] = Field(default_factory=list)
    normalized_entity: str | None = None
    normalized_metric: str | None = None
    fiscal_period: str | None = None
    unit: str | None = None
    search_text: str
    raw_text: str = ""
    token_count: int = Field(ge=0)
    is_standalone: bool = True
    projection_revision: int = Field(default=1, ge=1)
    embedding_digest: str = ""
    index_state: str = "pending"
    metadata: dict[str, Any] = Field(default_factory=dict)
