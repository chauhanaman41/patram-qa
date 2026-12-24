"""Dataset building, analytical view derivations, 100-view routing/validation, and safe exports."""

from .datasets import build_dataset_from_claims
from .derive import (
    derive_boxplot,
    derive_cdf,
    derive_decision_matrix,
    derive_dendrogram,
    derive_dumbbell,
    derive_funnel,
    derive_histogram,
    derive_kde,
    derive_kwic,
    derive_pareto,
    derive_pearson_matrix,
    derive_pivot,
    derive_qq,
    derive_quadrant,
    derive_spc,
    derive_view_data,
    derive_waffle,
    derive_waterfall,
)
from .export import export_answer_csv, export_answer_json, export_answer_pdf, sanitize_csv_cell, sanitize_svg
from .rank_views import COMPLEX_RESTRICTED_IDS, load_registry_specs, rank_views, validate_and_build_view_plan
from .validate import validate_view_eligibility

__all__ = [
    "COMPLEX_RESTRICTED_IDS",
    "build_dataset_from_claims",
    "derive_boxplot",
    "derive_cdf",
    "derive_decision_matrix",
    "derive_dendrogram",
    "derive_dumbbell",
    "derive_funnel",
    "derive_histogram",
    "derive_kde",
    "derive_kwic",
    "derive_pareto",
    "derive_pearson_matrix",
    "derive_pivot",
    "derive_qq",
    "derive_quadrant",
    "derive_spc",
    "derive_view_data",
    "derive_waffle",
    "derive_waterfall",
    "export_answer_csv",
    "export_answer_json",
    "export_answer_pdf",
    "load_registry_specs",
    "rank_views",
    "sanitize_csv_cell",
    "sanitize_svg",
    "validate_and_build_view_plan",
    "validate_view_eligibility",
]
