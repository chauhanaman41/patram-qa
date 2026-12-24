"""Chart axis calibration (linear/log), uncertainty intervals, and interval-safe comparisons."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal

from patram_qa.contracts.common import decimal_to_canonical_str
from patram_qa.contracts.evidence import PointExactness


@dataclass(frozen=True)
class AxisCalibration:
    axis_id: str
    scale: str  # "linear" or "log"
    tick1_pos: float
    tick1_val: float
    tick2_pos: float
    tick2_val: float
    check_pos: float
    check_val: float
    broken_axis: bool = False
    unit: str | None = None
    residual_tol_px: float = 2.0


@dataclass(frozen=True)
class CalibratedPoint:
    exactness: PointExactness
    value: Decimal | None
    low: Decimal | None
    high: Decimal | None
    uncertainty_px: float
    residual: float
    reason: str = ""


def calibrate_linear(pos: float, p1: float, v1: float, p2: float, v2: float) -> float:
    if p2 == p1:
        raise ValueError("Tick positions must be distinct")
    return v1 + (pos - p1) * (v2 - v1) / (p2 - p1)


def calibrate_log(pos: float, p1: float, v1: float, p2: float, v2: float) -> float:
    if v1 <= 0 or v2 <= 0:
        raise ValueError("Log scale rejects nonpositive ticks")
    if p2 == p1:
        raise ValueError("Tick positions must be distinct")
    lv1, lv2 = math.log10(v1), math.log10(v2)
    lval = lv1 + (pos - p1) * (lv2 - lv1) / (p2 - p1)
    return 10.0**lval


def calibrate_point(
    pixel_pos: float,
    axis: AxisCalibration,
    *,
    mark_thickness_px: float = 2.0,
    printed_label: str | None = None,
) -> CalibratedPoint:
    """Calibrate an unlabeled chart point with check-tick verification and uncertainty bounds."""
    if printed_label is not None and printed_label.strip() != "":
        try:
            d = Decimal(printed_label.strip().replace(",", "").replace("%", ""))
            return CalibratedPoint(PointExactness.EXACT, d, d, d, 0.0, 0.0, "printed_label")
        except Exception:
            pass

    if axis.broken_axis:
        return CalibratedPoint(PointExactness.UNREADABLE, None, None, None, 0.0, 0.0, "broken_axis_rejected")

    p_lo, p_hi = min(axis.tick1_pos, axis.tick2_pos), max(axis.tick1_pos, axis.tick2_pos)
    if pixel_pos < p_lo - 1e-6 or pixel_pos > p_hi + 1e-6:
        return CalibratedPoint(
            PointExactness.UNREADABLE, None, None, None, 0.0, 0.0, "extrapolation_rejected"
        )

    try:
        if axis.scale == "log":
            predicted_check = calibrate_log(
                axis.check_pos, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
            )
            center = calibrate_log(pixel_pos, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val)
        elif axis.scale == "linear":
            predicted_check = calibrate_linear(
                axis.check_pos, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
            )
            center = calibrate_linear(
                pixel_pos, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
            )
        else:
            return CalibratedPoint(
                PointExactness.UNREADABLE, None, None, None, 0.0, 0.0, f"unsupported_scale:{axis.scale}"
            )
    except ValueError as exc:
        return CalibratedPoint(PointExactness.UNREADABLE, None, None, None, 0.0, 0.0, str(exc))

    residual = abs(predicted_check - axis.check_val)
    scale_per_px = abs(axis.tick2_val - axis.tick1_val) / max(1e-9, abs(axis.tick2_pos - axis.tick1_pos))
    if axis.scale == "linear" and residual > axis.residual_tol_px * scale_per_px * 1.5:
        return CalibratedPoint(
            PointExactness.UNREADABLE, None, None, None, 0.0, residual, "inconsistent_check_tick"
        )
    if (
        axis.scale == "log"
        and axis.check_val > 0
        and abs(math.log10(predicted_check) - math.log10(axis.check_val)) > 0.05
    ):
        return CalibratedPoint(
            PointExactness.UNREADABLE, None, None, None, 0.0, residual, "inconsistent_log_check_tick"
        )

    unc_px = 2.0 + 0.5 * max(0.0, mark_thickness_px)
    if axis.scale == "linear":
        lo_val = calibrate_linear(
            pixel_pos - unc_px, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
        )
        hi_val = calibrate_linear(
            pixel_pos + unc_px, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
        )
        low, high = min(lo_val, hi_val) - residual, max(lo_val, hi_val) + residual
    else:
        lo_val = calibrate_log(
            pixel_pos - unc_px, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
        )
        hi_val = calibrate_log(
            pixel_pos + unc_px, axis.tick1_pos, axis.tick1_val, axis.tick2_pos, axis.tick2_val
        )
        low, high = min(lo_val, hi_val), max(lo_val, hi_val)

    return CalibratedPoint(
        exactness=PointExactness.ESTIMATED,
        value=Decimal(decimal_to_canonical_str(str(round(center, 6)))),
        low=Decimal(decimal_to_canonical_str(str(round(low, 6)))),
        high=Decimal(decimal_to_canonical_str(str(round(high, 6)))),
        uncertainty_px=unc_px,
        residual=residual,
        reason="calibrated_interval",
    )


def check_threshold_interval(low: Decimal, high: Decimal, op: str, threshold: Decimal) -> tuple[bool, str]:
    """A threshold claim is valid ONLY when ALL admissible intervals [low, high] satisfy the inequality."""
    if op == ">":
        return (low > threshold, "supported" if low > threshold else "interval_straddles_or_below")
    if op == ">=":
        return (low >= threshold, "supported" if low >= threshold else "interval_straddles_or_below")
    if op == "<":
        return (high < threshold, "supported" if high < threshold else "interval_straddles_or_above")
    if op == "<=":
        return (high <= threshold, "supported" if high <= threshold else "interval_straddles_or_above")
    if op == "==":
        return (
            low == high == threshold,
            "supported" if low == high == threshold else "estimated_cannot_answer_exact",
        )
    raise ValueError(f"Unsupported threshold op: {op}")


def check_monotonic_trend(
    intervals: list[tuple[Decimal, Decimal]], direction: str = "increasing"
) -> tuple[bool, str]:
    """Strict monotonic trend requires EVERY adjacent pair to preserve direction across all admissible intervals."""
    if len(intervals) < 2:
        return False, "insufficient_observations"
    for (lo1, hi1), (lo2, hi2) in zip(intervals, intervals[1:]):
        if direction == "increasing" and not (lo2 > hi1):
            return False, "not_strictly_increasing"
        if direction == "decreasing" and not (hi2 < lo1):
            return False, "not_strictly_decreasing"
    return True, f"strictly_{direction}"
