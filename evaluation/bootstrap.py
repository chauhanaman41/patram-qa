"""Paired 10,000-resample family-cluster bootstrap confidence intervals (seed 42)."""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any


def paired_family_bootstrap(
    records: list[dict[str, Any]],
    *,
    arm_a_key: str = "arm_a_correct",
    arm_b_key: str = "arm_b_correct",
    family_key: str = "family_id",
    n_resamples: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute paired delta (B - A) 95% CI resampling whole document families together."""
    by_fam: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for r in records:
        by_fam[str(r[family_key])].append((float(r[arm_a_key]), float(r[arm_b_key])))
    families = sorted(by_fam.keys())
    if not families:
        return {"delta": 0.0, "ci_low": 0.0, "ci_high": 0.0, "families": 0, "resamples": 0}

    rng = random.Random(seed)
    obs_a = sum(a for f in families for a, _ in by_fam[f])
    obs_b = sum(b for f in families for _, b in by_fam[f])
    obs_n = sum(len(by_fam[f]) for f in families)
    obs_delta = (obs_b - obs_a) / obs_n

    deltas: list[float] = []
    for _ in range(n_resamples):
        sa = sb = sn = 0.0
        for _ in range(len(families)):
            f = rng.choice(families)
            for a, b in by_fam[f]:
                sa += a
                sb += b
                sn += 1.0
        deltas.append((sb - sa) / max(1.0, sn))
    deltas.sort()
    lo = deltas[int(0.025 * (n_resamples - 1))]
    hi = deltas[int(0.975 * (n_resamples - 1))]
    return {
        "delta": round(obs_delta, 6),
        "ci_low": round(lo, 6),
        "ci_high": round(hi, 6),
        "families": len(families),
        "resamples": n_resamples,
        "seed": seed,
    }
