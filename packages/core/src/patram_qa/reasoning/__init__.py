"""Typed query planning, allowlisted Decimal operators, verification, calibrated gate, and localization."""

from .compose import compile_citations, compose_answer
from .gate import (
    CalibratorArtifact,
    GateDecision,
    GateFeatures,
    evaluate_gate_with_rescue,
    fit_calibrator,
    select_max_coverage_threshold,
    wilson_upper_bound,
)
from .localize import localize_output
from .operators import (
    OperatorResult,
    apply_operator,
    compute_clause_diff,
    compute_dense_ranks,
    compute_growth_pct,
    compute_quantile_type7,
    compute_sample_std,
    compute_weighted_mean,
    execute_plan_node,
)
from .plan import QwenPlanner, RuleGlossaryPlanner, build_query_plan
from .units import convert_compatible_unit, normalize_scale_multiplier
from .validate import validate_query_plan
from .verify import VerificationResult, hard_gate_claim

__all__ = [
    "CalibratorArtifact",
    "GateDecision",
    "GateFeatures",
    "OperatorResult",
    "QwenPlanner",
    "RuleGlossaryPlanner",
    "VerificationResult",
    "apply_operator",
    "build_query_plan",
    "compile_citations",
    "compose_answer",
    "compute_clause_diff",
    "compute_dense_ranks",
    "compute_growth_pct",
    "compute_quantile_type7",
    "compute_sample_std",
    "compute_weighted_mean",
    "convert_compatible_unit",
    "evaluate_gate_with_rescue",
    "execute_plan_node",
    "fit_calibrator",
    "hard_gate_claim",
    "localize_output",
    "normalize_scale_multiplier",
    "select_max_coverage_threshold",
    "validate_query_plan",
    "wilson_upper_bound",
]
