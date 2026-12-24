"""Calibrated logistic + isotonic support gate with Wilson 95% upper bound & single bounded rescue (C14)."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class GateFeatures:
    reranker_score: float
    conflict_margin: float
    exact_slot_coverage: float
    parser_agreement: float
    verifier_supported: float
    evidence_completeness: float
    modality: str = "table"

    def to_vector(self) -> np.ndarray:
        return np.array(
            [
                self.reranker_score,
                self.conflict_margin,
                self.exact_slot_coverage,
                self.parser_agreement,
                self.verifier_supported,
                self.evidence_completeness,
                1.0 if self.modality == "table" else 0.0,
                1.0 if self.modality == "chart" else 0.0,
                1.0 if self.modality == "prose" else 0.0,
            ],
            dtype=np.float64,
        )


def wilson_upper_bound(successes: int, total: int, z: float = 1.6448536269514722) -> float:
    """One-sided 95% Wilson score upper bound for false-answer rate."""
    if total <= 0:
        return 1.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = p + (z * z) / (2.0 * total)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)
    return min(1.0, (center + margin) / denom)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def _fit_isotonic_pav(scores: np.ndarray, labels: np.ndarray) -> list[tuple[float, float]]:
    """Pool-Adjacent-Violators isotonic calibration returning piecewise monotone (x, y) knots."""
    order = np.argsort(scores)
    xs = scores[order]
    ys = labels[order].astype(np.float64)
    blocks: list[list[float]] = []  # [sum_y, count, x_max]
    for x, y in zip(xs, ys):
        blocks.append([float(y), 1.0, float(x)])
        while len(blocks) >= 2:
            m1 = blocks[-2][0] / blocks[-2][1]
            m2 = blocks[-1][0] / blocks[-1][1]
            if m1 > m2:
                b = blocks.pop()
                blocks[-1][0] += b[0]
                blocks[-1][1] += b[1]
                blocks[-1][2] = b[2]
            else:
                break
    return [(b[2], b[0] / b[1]) for b in blocks]


def _apply_isotonic(knots: list[tuple[float, float]], prob: float) -> float:
    if not knots:
        return prob
    for x_max, y in knots:
        if prob <= x_max:
            return y
    return knots[-1][1]


@dataclass
class CalibratorArtifact:
    weights: list[float]
    bias: float
    isotonic_knots: list[tuple[float, float]]
    threshold: float
    rescue_margin: float = 0.10
    target_false_answer_upper: float = 0.05
    version: str = "v1"
    audit_positives: int = 0
    audit_negatives: int = 0
    wilson_upper: float = 1.0
    certified: bool = False

    def predict_proba(self, features: GateFeatures) -> float:
        x = features.to_vector()
        w = np.asarray(self.weights, dtype=np.float64)
        raw = float(_sigmoid(np.array([np.dot(w, x) + self.bias]))[0])
        return max(0.0, min(1.0, _apply_isotonic(self.isotonic_knots, raw)))

    def save(self, path: Path | str) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(
                {
                    "weights": self.weights,
                    "bias": self.bias,
                    "isotonic_knots": self.isotonic_knots,
                    "threshold": self.threshold,
                    "rescue_margin": self.rescue_margin,
                    "target_false_answer_upper": self.target_false_answer_upper,
                    "version": self.version,
                    "audit_positives": self.audit_positives,
                    "audit_negatives": self.audit_negatives,
                    "wilson_upper": self.wilson_upper,
                    "certified": self.certified,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path | str) -> CalibratorArtifact:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            weights=list(d["weights"]),
            bias=float(d["bias"]),
            isotonic_knots=[(float(a), float(b)) for a, b in d["isotonic_knots"]],
            threshold=float(d["threshold"]),
            rescue_margin=float(d.get("rescue_margin", 0.10)),
            target_false_answer_upper=float(d.get("target_false_answer_upper", 0.05)),
            version=str(d.get("version", "v1")),
            audit_positives=int(d.get("audit_positives", 0)),
            audit_negatives=int(d.get("audit_negatives", 0)),
            wilson_upper=float(d.get("wilson_upper", 1.0)),
            certified=bool(d.get("certified", False)),
        )


def select_max_coverage_threshold(
    probs: list[float],
    labels: list[int],
    *,
    target_false_answer_upper: float = 0.05,
) -> tuple[float, float, bool]:
    """Select minimum threshold maximizing coverage while 95% one-sided Wilson upper bound <= target."""
    neg_total = sum(1 for y in labels if y == 0)
    if neg_total == 0:
        return 1.0, 1.0, False
    candidates = sorted({round(p, 4) for p in probs} | {0.5, 0.7, 0.8, 0.9, 0.95, 1.0})
    for t in candidates:
        fp = sum(1 for p, y in zip(probs, labels) if y == 0 and p >= t)
        upper = wilson_upper_bound(fp, neg_total)
        if upper <= target_false_answer_upper:
            return t, upper, True
    # No threshold met the target bound; fail safe with threshold=1.0 and certified=False.
    fp_all = sum(1 for p, y in zip(probs, labels) if y == 0 and p >= 1.0)
    return 1.0, wilson_upper_bound(fp_all, neg_total), False


def fit_calibrator(
    samples: list[tuple[GateFeatures, int]],
    *,
    target_false_answer_upper: float = 0.05,
    l2_reg: float = 0.1,
    steps: int = 300,
    lr: float = 0.25,
    version: str = "v1",
) -> CalibratorArtifact:
    """Fit L2-regularized logistic regression + isotonic calibration on held-out calibration data."""
    if not samples:
        raise ValueError("Cannot fit calibrator with empty samples")
    X = np.vstack([f.to_vector() for f, _ in samples])
    y = np.asarray([lbl for _, lbl in samples], dtype=np.float64)
    w = np.zeros(X.shape[1], dtype=np.float64)
    b = 0.0
    n = float(len(samples))
    for _ in range(steps):
        p = _sigmoid(X @ w + b)
        diff = p - y
        grad_w = (X.T @ diff) / n + l2_reg * w / n
        grad_b = float(np.sum(diff) / n)
        w -= lr * grad_w
        b -= lr * grad_b
    raw_probs = _sigmoid(X @ w + b)
    knots = _fit_isotonic_pav(raw_probs, y) if len(samples) >= 30 else []
    cal_probs = [_apply_isotonic(knots, float(p)) for p in raw_probs]
    thr, upper, certified = select_max_coverage_threshold(
        cal_probs, [int(lbl) for lbl in y], target_false_answer_upper=target_false_answer_upper
    )
    return CalibratorArtifact(
        weights=[round(float(v), 6) for v in w],
        bias=round(float(b), 6),
        isotonic_knots=[(round(a, 6), round(c, 6)) for a, c in knots],
        threshold=thr,
        target_false_answer_upper=target_false_answer_upper,
        version=version,
        audit_positives=int(np.sum(y == 1)),
        audit_negatives=int(np.sum(y == 0)),
        wilson_upper=round(upper, 6),
        certified=certified,
    )


@dataclass(frozen=True)
class GateDecision:
    accepted: bool
    probability: float
    threshold: float
    rescue_attempted: bool
    recovered_by_rescue: bool
    reason: str
    calibrator_version: str
    features: dict[str, float] = field(default_factory=dict)


def evaluate_gate_with_rescue(
    calibrator: CalibratorArtifact,
    features: GateFeatures,
    *,
    hard_valid: bool,
    rescue_fn: Callable[[], tuple[bool, GateFeatures]] | None = None,
    enable_rescue: bool = True,
) -> GateDecision:
    """Enforce hard gate, score probability, and optionally attempt ONE rescue within rescue_margin."""
    if not hard_valid:
        return GateDecision(
            accepted=False,
            probability=0.0,
            threshold=calibrator.threshold,
            rescue_attempted=False,
            recovered_by_rescue=False,
            reason="hard_gate_failed",
            calibrator_version=calibrator.version,
        )

    prob = calibrator.predict_proba(features)
    if prob >= calibrator.threshold:
        return GateDecision(
            accepted=True,
            probability=round(prob, 6),
            threshold=calibrator.threshold,
            rescue_attempted=False,
            recovered_by_rescue=False,
            reason="accepted_initial",
            calibrator_version=calibrator.version,
        )

    if enable_rescue and rescue_fn is not None and (calibrator.threshold - prob) <= calibrator.rescue_margin:
        rescued_hard_valid, rescued_features = rescue_fn()
        if rescued_hard_valid:
            rescued_prob = calibrator.predict_proba(rescued_features)
            if rescued_prob >= calibrator.threshold:
                return GateDecision(
                    accepted=True,
                    probability=round(rescued_prob, 6),
                    threshold=calibrator.threshold,
                    rescue_attempted=True,
                    recovered_by_rescue=True,
                    reason="accepted_after_single_rescue",
                    calibrator_version=calibrator.version,
                )
        return GateDecision(
            accepted=False,
            probability=round(prob, 6),
            threshold=calibrator.threshold,
            rescue_attempted=True,
            recovered_by_rescue=False,
            reason="rejected_after_single_rescue",
            calibrator_version=calibrator.version,
        )

    return GateDecision(
        accepted=False,
        probability=round(prob, 6),
        threshold=calibrator.threshold,
        rescue_attempted=False,
        recovered_by_rescue=False,
        reason="below_threshold",
        calibrator_version=calibrator.version,
    )
