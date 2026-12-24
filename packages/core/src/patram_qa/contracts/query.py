"""Typed query plan contracts with zero executable strings."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import Field

from .common import CanonicalModel


class QueryIntent(StrEnum):
    LOOKUP = "lookup"
    COMPARE = "compare"
    TREND = "trend"
    RANK = "rank"
    ROLLUP = "rollup"
    CALCULATION = "calculation"
    DIFF = "diff"
    DISTRIBUTION = "distribution"
    CORRELATION = "correlation"
    PROCESS = "process"
    HIERARCHY = "hierarchy"
    GEO = "geo"
    TIMELINE = "timeline"
    CONCORDANCE = "concordance"
    EXACT_CHECK = "exact_check"
    CLAUSE = "clause"
    CLARIFY = "clarify"


class PeriodConstraint(CanonicalModel):
    label: str
    calendar: str = "issuer"
    start: str | None = None
    end: str | None = None


class QueryFilter(CanonicalModel):
    field: str
    op: str = Field(pattern=r"^(eq|neq|in|not_in|gt|gte|lt|lte)$")
    value: Any
    explicit: bool = True


class SlotValue(CanonicalModel):
    raw: str
    normalized: str
    offsets: tuple[int, int] | None = None
    source: str = "rule"
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    alternatives: list[str] = Field(default_factory=list)
    explicit: bool = True


class QueryPlan(CanonicalModel):
    intent: QueryIntent = QueryIntent.LOOKUP
    entities: list[str] = Field(default_factory=list)
    metric: str | None = None
    periods: list[PeriodConstraint] = Field(default_factory=list)
    unit: str | None = None
    jurisdiction: str | None = None
    version_ids: list[str] = Field(default_factory=list)
    filters: list[QueryFilter] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    group_by: list[str] = Field(default_factory=list)
    order: str | None = None
    operation: str = "lookup"
    locale: str = "en"
    response_locale: str = "en"
    required_coverage: str = "all_requested"
    requested_view: int | str | None = "auto"
    precision_requirement: str = "any"
    exact_codes: list[str] = Field(default_factory=list)
    protected_literals: dict[str, str] = Field(default_factory=dict)
    slots: dict[str, SlotValue] = Field(default_factory=dict)
    unresolved_slots: list[str] = Field(default_factory=list)
    ambiguous_choices: list[dict[str, Any]] = Field(default_factory=list)
    prior_answer_id: str | None = None
    planner_provider: str = "rule_glossary_planner"
    threshold_value: str | None = None
    threshold_op: str | None = None
    comparison_mode: str = "strict_all"
    parameters: dict[str, Any] = Field(default_factory=dict)
