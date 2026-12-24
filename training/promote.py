"""Adapter promotion gate implementing guide 09 paired comparison rules."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PromotionDecision:
    promote: bool
    reasons: list[str]


def decide_adapter_promotion(
    *,
    paired_ci_lower: float,
    frozen_false_answer_rate: float,
    tuned_false_answer_rate: float,
    max_language_regression_pp: float,
) -> PromotionDecision:
    reasons: list[str] = []
    if paired_ci_lower <= 0.0:
        reasons.append(f"paired_ci_lower_not_positive:{paired_ci_lower}")
    if tuned_false_answer_rate > frozen_false_answer_rate:
        reasons.append(f"false_answer_rate_increased:{tuned_false_answer_rate}>{frozen_false_answer_rate}")
    if max_language_regression_pp > 2.0:
        reasons.append(f"language_regression_exceeds_2pp:{max_language_regression_pp}")
    return PromotionDecision(promote=len(reasons) == 0, reasons=reasons or ["meets_all_promotion_gates"])
