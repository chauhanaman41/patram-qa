"""Lossless evidence structures: tables, charts, footnotes, relations, claims, projections, provenance."""

from .charts import (
    AxisCalibration,
    CalibratedPoint,
    calibrate_linear,
    calibrate_log,
    calibrate_point,
    check_monotonic_trend,
    check_threshold_interval,
)
from .claims import compile_claim
from .footnotes import verify_footnote_coverage
from .projections import (
    ProjectedDocument,
    build_canonical_json_projection,
    build_markdown_projection,
    build_search_text_projection,
    build_semantic_html_projection,
    build_table_description,
    verify_projection_roundtrip,
)
from .provenance import LeafPointer, resolve_projected_range
from .relations import validate_acyclic_derivations, validate_edges
from .tables import (
    ParsedTable,
    TableCellSpec,
    build_table_occupancy,
    can_continue_table,
    parse_numeric_value,
    resolve_unit_and_scale,
    verify_table_totals,
)

__all__ = [
    "AxisCalibration",
    "CalibratedPoint",
    "LeafPointer",
    "ParsedTable",
    "ProjectedDocument",
    "TableCellSpec",
    "build_canonical_json_projection",
    "build_markdown_projection",
    "build_search_text_projection",
    "build_semantic_html_projection",
    "build_table_description",
    "build_table_occupancy",
    "calibrate_linear",
    "calibrate_log",
    "calibrate_point",
    "can_continue_table",
    "check_monotonic_trend",
    "check_threshold_interval",
    "compile_claim",
    "parse_numeric_value",
    "resolve_projected_range",
    "resolve_unit_and_scale",
    "validate_acyclic_derivations",
    "validate_edges",
    "verify_footnote_coverage",
    "verify_projection_roundtrip",
    "verify_table_totals",
]
