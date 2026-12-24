"""Deterministic backend analytical derivations matching every math oracle in docs/views/01..11."""

from __future__ import annotations

import math
from collections import defaultdict
from decimal import Decimal
from typing import Any

from patram_qa.contracts.views import Dataset
from patram_qa.reasoning.operators import compute_dense_ranks, compute_quantile_type7, compute_sample_std


def derive_pivot(rows: list[dict[str, Any]], row_key: str, col_key: str, val_key: str) -> dict[str, Any]:
    """Leaf-only rollup rejecting subtotal rows; A=2+3, B=4 -> grand total 9."""
    matrix: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    row_totals: dict[str, Decimal] = defaultdict(Decimal)
    col_totals: dict[str, Decimal] = defaultdict(Decimal)
    grand = Decimal("0")
    for r in rows:
        if r.get("is_subtotal"):
            continue
        rv = str(r[row_key])
        cv = str(r[col_key])
        v = r.get(val_key)
        if v is None:
            continue
        d = Decimal(str(v))
        matrix[rv][cv] += d
        row_totals[rv] += d
        col_totals[cv] += d
        grand += d
    return {
        "matrix": {rk: {ck: float(val) for ck, val in cols.items()} for rk, cols in matrix.items()},
        "row_totals": {k: float(v) for k, v in row_totals.items()},
        "col_totals": {k: float(v) for k, v in col_totals.items()},
        "grand_total": float(grand),
    }


def derive_decision_matrix(
    options: list[dict[str, Any]],
    weights: dict[str, float],
    *,
    directions: dict[str, str] | None = None,
    bounds: dict[str, tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Weighted scoring (e.g. 0.6*80 + 0.4*50 = 68); requires weights summing to 1.0."""
    if not weights:
        raise ValueError("missing_weights")
    w_sum = sum(float(v) for v in weights.values())
    if abs(w_sum - 1.0) > 1e-6:
        raise ValueError(f"weights_must_sum_to_one:{w_sum:.6f}")
    dirs = directions or {}
    results: list[dict[str, Any]] = []
    for opt in options:
        scores = opt.get("scores", {})
        total = 0.0
        contribs: dict[str, float] = {}
        for crit, w in weights.items():
            raw = scores.get(crit)
            if raw is None:
                raise ValueError(f"missing_score:{opt.get('option')}:{crit}")
            val = float(raw)
            if bounds and crit in bounds:
                lo, hi = bounds[crit]
                if hi <= lo:
                    raise ValueError(f"invalid_bounds:{crit}")
                norm = (val - lo) / (hi - lo)
                if dirs.get(crit, "benefit") == "cost":
                    norm = 1.0 - norm
                contrib = float(w) * norm
            else:
                contrib = float(w) * (val if dirs.get(crit, "benefit") == "benefit" else -val)
            contribs[crit] = round(contrib, 6)
            total += contrib
        results.append({"option": opt.get("option"), "contributions": contribs, "total": round(total, 6)})
    results.sort(key=lambda x: -x["total"])
    return {"ranked": results, "weights": weights}


def derive_dumbbell(
    rows: list[dict[str, Any]], entity_key: str, period_key: str, value_key: str, earlier: Any, later: Any
) -> dict[str, Any]:
    """Pair before/after values; 10->7 yields -3; unpaired entries stay separate with no delta."""
    by_ent: dict[str, dict[Any, float]] = defaultdict(dict)
    for r in rows:
        if r.get(value_key) is None:
            continue
        by_ent[str(r[entity_key])][r[period_key]] = float(r[value_key])
    pairs: list[dict[str, Any]] = []
    unpaired: list[dict[str, Any]] = []
    for ent, vals in by_ent.items():
        if earlier in vals and later in vals:
            pairs.append(
                {
                    "entity": ent,
                    "earlier": vals[earlier],
                    "later": vals[later],
                    "delta": round(vals[later] - vals[earlier], 6),
                }
            )
        else:
            unpaired.append({"entity": ent, "observations": vals})
    pairs.sort(key=lambda x: -float(x["delta"]))
    return {"pairs": pairs, "unpaired": unpaired}


def derive_waffle(parts: list[tuple[str, float]]) -> dict[str, Any]:
    """Allocate 10x10=100 squares via largest-remainder method (3 equal parts -> 34, 33, 33)."""
    total = sum(v for _, v in parts)
    if total <= 0 or any(v < 0 for _, v in parts):
        raise ValueError("waffle_requires_nonnegative_parts_and_positive_total")
    exact = [(name, (val / total) * 100.0) for name, val in parts]
    floors = [(i, name, math.floor(pct), pct - math.floor(pct)) for i, (name, pct) in enumerate(exact)]
    remainder = 100 - sum(f[2] for f in floors)
    by_rem = sorted(floors, key=lambda x: (-x[3], x[0]))
    alloc = {f[1]: f[2] for f in floors}
    for i in range(remainder):
        alloc[by_rem[i][1]] += 1
    return {
        "cells": [{"label": name, "count": alloc[name], "exact_pct": round(pct, 4)} for name, pct in exact],
        "total_cells": 100,
    }


def derive_waterfall(
    opening: float, deltas: list[tuple[str, float]], stated_closing: float | None = None
) -> dict[str, Any]:
    """Running balance bridge; 100 +20 -5 -> 115; flags discrepancy if stated_closing != computed."""
    running = opening
    steps = [{"label": "Opening", "start": 0.0, "end": opening, "delta": opening, "kind": "total"}]
    for lbl, d in deltas:
        nxt = running + d
        steps.append({"label": lbl, "start": running, "end": nxt, "delta": d, "kind": "delta"})
        running = nxt
    discrepancy = (stated_closing - running) if stated_closing is not None else 0.0
    steps.append({"label": "Closing", "start": 0.0, "end": running, "delta": running, "kind": "total"})
    return {
        "steps": steps,
        "computed_closing": round(running, 6),
        "stated_closing": stated_closing,
        "discrepancy": round(discrepancy, 6),
        "has_discrepancy": abs(discrepancy) > 1e-9,
    }


def derive_funnel(stages: list[tuple[str, float]], *, allow_reentry: bool = False) -> dict[str, Any]:
    """Stage conversion and cumulative loss; 100->80->40 -> 80%, 50%."""
    if not stages or stages[0][1] <= 0:
        raise ValueError("funnel_requires_positive_initial_stage")
    first = stages[0][1]
    out = []
    warnings = []
    for i, (name, count) in enumerate(stages):
        prev = stages[i - 1][1] if i > 0 else count
        if i > 0 and count > prev and not allow_reentry:
            warnings.append(f"non_monotonic_stage:{name}")
        conv = (count / prev) * 100.0 if prev > 0 else 0.0
        cum = (count / first) * 100.0
        out.append(
            {
                "stage": name,
                "count": count,
                "step_conversion_pct": round(conv, 4),
                "cumulative_pct": round(cum, 4),
            }
        )
    return {"stages": out, "warnings": warnings}


def derive_histogram(values: list[float]) -> dict[str, Any]:
    """Freedman-Diaconis bin width 2*IQR/n^(1/3), fallback sqrt(n); constant sample -> 1 bin."""
    if not values:
        return {"bins": []}
    s = sorted(float(v) for v in values)
    lo, hi = s[0], s[-1]
    if lo == hi:
        return {"bins": [{"x0": lo, "x1": hi, "count": len(s)}], "bin_width": 0.0}
    n = len(s)
    q1 = compute_quantile_type7(s, 0.25)
    q3 = compute_quantile_type7(s, 0.75)
    iqr = q3 - q1
    if iqr > 0:
        width = 2.0 * iqr / (n ** (1.0 / 3.0))
        k = max(1, int(math.ceil((hi - lo) / width)))
    else:
        k = max(1, int(math.ceil(math.sqrt(n))))
        width = (hi - lo) / k
    bins = [{"x0": lo + i * width, "x1": lo + (i + 1) * width, "count": 0} for i in range(k)]
    for v in s:
        idx = k - 1 if v >= hi else min(k - 1, max(0, int((v - lo) / width)))
        bins[idx]["count"] += 1
    return {"bins": bins, "bin_width": width}


def derive_boxplot(values: list[float]) -> dict[str, Any]:
    """Type-7 quartiles, median, 1.5*IQR whiskers, and individual outliers."""
    if not values:
        raise ValueError("empty_sample")
    s = sorted(float(v) for v in values)
    q1 = compute_quantile_type7(s, 0.25)
    med = compute_quantile_type7(s, 0.50)
    q3 = compute_quantile_type7(s, 0.75)
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    inside = [v for v in s if lo_fence <= v <= hi_fence]
    outliers = [v for v in s if v < lo_fence or v > hi_fence]
    return {
        "n": len(s),
        "q1": q1,
        "median": med,
        "q3": q3,
        "whisker_low": inside[0] if inside else s[0],
        "whisker_high": inside[-1] if inside else s[-1],
        "outliers": outliers,
    }


def derive_kde(values: list[float], *, grid_points: int = 80) -> dict[str, Any]:
    """Gaussian KDE with bandwidth 1.06 * sample_SD * n^(-1/5), requires n>=20 and nonzero variance."""
    if len(values) < 20:
        raise ValueError("kde_requires_at_least_20_observations")
    sd = compute_sample_std(values)
    if sd <= 0:
        raise ValueError("kde_rejects_zero_variance")
    n = len(values)
    bw = 1.06 * sd * (n ** (-0.2))
    lo = min(values) - 4.0 * bw
    hi = max(values) + 4.0 * bw
    step = (hi - lo) / max(1, grid_points - 1)
    coeff = 1.0 / (n * bw * math.sqrt(2.0 * math.pi))
    pts = []
    for i in range(grid_points):
        x = lo + i * step
        y = coeff * sum(math.exp(-0.5 * ((x - v) / bw) ** 2) for v in values)
        pts.append({"x": x, "density": y})
    area = sum(0.5 * (pts[i]["density"] + pts[i + 1]["density"]) * step for i in range(len(pts) - 1))
    return {"bandwidth": bw, "points": pts, "area": round(area, 5)}


def derive_cdf(values: list[float]) -> list[dict[str, float]]:
    """Empirical right-continuous F(x) = count(v <= x) / n combining ties into one jump."""
    if not values:
        return []
    s = sorted(float(v) for v in values)
    n = len(s)
    out: list[dict[str, float]] = []
    i = 0
    while i < n:
        x = s[i]
        while i < n and s[i] == x:
            i += 1
        out.append({"x": x, "cdf": i / n})
    return out


def derive_qq(values: list[float]) -> dict[str, Any]:
    """Normal Q-Q points against inverse standard normal at (i-0.5)/n."""
    if len(values) < 10:
        raise ValueError("qq_requires_at_least_10_observations")
    sd = compute_sample_std(values)
    if sd <= 0:
        raise ValueError("qq_rejects_zero_variance")
    from statistics import NormalDist

    nd = NormalDist()
    s = sorted(float(v) for v in values)
    n = len(s)
    pts = [{"theoretical": nd.inv_cdf((i + 0.5) / n), "observed": s[i]} for i in range(n)]
    return {"points": pts}


def derive_pearson_matrix(rows: list[dict[str, Any]], fields: list[str]) -> dict[str, Any]:
    """Symmetric Pearson r matrix on common complete cases (n>=3); constant fields undefined (None)."""
    mat: dict[str, dict[str, float | None]] = {}
    for f1 in fields:
        mat[f1] = {}
        for f2 in fields:
            pairs = [
                (float(r[f1]), float(r[f2])) for r in rows if r.get(f1) is not None and r.get(f2) is not None
            ]
            if len(pairs) < 3:
                mat[f1][f2] = None
                continue
            xs = [p[0] for p in pairs]
            ys = [p[1] for p in pairs]
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            vx = sum((x - mx) ** 2 for x in xs)
            vy = sum((y - my) ** 2 for y in ys)
            if vx == 0 or vy == 0:
                mat[f1][f2] = None
            else:
                r = sum((x - mx) * (y - my) for x, y in pairs) / math.sqrt(vx * vy)
                mat[f1][f2] = round(r, 6)
    return {"fields": fields, "matrix": mat}


def derive_dendrogram(items: list[tuple[str, list[float]]]) -> dict[str, Any]:
    """Euclidean average-linkage hierarchical clustering (scalar 0,1,10 merges 0 with 1 first)."""
    if len(items) < 2:
        raise ValueError("dendrogram_requires_at_least_2_items")
    clusters: list[dict[str, Any]] = [{"id": lbl, "members": [vec], "height": 0.0} for lbl, vec in items]
    merges: list[dict[str, Any]] = []

    def _avg_dist(c1: list[list[float]], c2: list[list[float]]) -> float:
        total = 0.0
        for a in c1:
            for b in c2:
                total += math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
        return total / (len(c1) * len(c2))

    step = 0
    while len(clusters) > 1:
        best_i, best_j, best_d = 0, 1, float("inf")
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                d = _avg_dist(clusters[i]["members"], clusters[j]["members"])
                if d < best_d:
                    best_i, best_j, best_d = i, j, d
        c_j = clusters.pop(best_j)
        c_i = clusters.pop(best_i)
        merged = {
            "id": f"cluster_{step}",
            "left": c_i["id"],
            "right": c_j["id"],
            "members": c_i["members"] + c_j["members"],
            "height": round(best_d, 6),
        }
        merges.append({"step": step, "left": c_i["id"], "right": c_j["id"], "distance": round(best_d, 6)})
        clusters.append(merged)
        step += 1
    return {"merges": merges}


def derive_spc(values: list[float]) -> dict[str, Any]:
    """Individuals control chart (n>=20): mean +/- 3 * mean_moving_range / 1.128."""
    if len(values) < 20:
        raise ValueError("spc_requires_at_least_20_observations")
    mean = sum(values) / len(values)
    mrs = [abs(values[i] - values[i - 1]) for i in range(1, len(values))]
    mean_mr = sum(mrs) / len(mrs)
    if mean_mr == 0:
        raise ValueError("spc_rejects_zero_variation")
    sigma_est = mean_mr / 1.128
    ucl = mean + 3.0 * sigma_est
    lcl = mean - 3.0 * sigma_est
    oos = [i for i, v in enumerate(values) if v > ucl or v < lcl]
    return {"mean": mean, "ucl": ucl, "lcl": lcl, "out_of_control_indices": oos}


def derive_pareto(items: list[tuple[str, float]], threshold_pct: float = 80.0) -> dict[str, Any]:
    """Sort descending, compute cumulative share; 50,30,20 crosses 80% at 2nd category."""
    if any(v < 0 for _, v in items):
        raise ValueError("pareto_rejects_negative_values")
    total = sum(v for _, v in items)
    if total <= 0:
        raise ValueError("pareto_rejects_zero_total")
    sorted_items = sorted(items, key=lambda kv: (-kv[1], kv[0]))
    cum = 0.0
    crossing_idx: int | None = None
    out = []
    for i, (lbl, val) in enumerate(sorted_items):
        cum += val
        pct = (cum / total) * 100.0
        if crossing_idx is None and pct >= threshold_pct - 1e-9:
            crossing_idx = i
        out.append(
            {
                "label": lbl,
                "value": val,
                "share_pct": round((val / total) * 100.0, 4),
                "cum_pct": round(pct, 4),
            }
        )
    return {"items": out, "total": total, "crossing_index": crossing_idx, "threshold_pct": threshold_pct}


def derive_quadrant(
    points: list[dict[str, Any]], x_key: str, y_key: str, x_cutoff: float, y_cutoff: float
) -> list[dict[str, Any]]:
    """Assign quadrants using >= for high side (point on both cutoffs enters high/high)."""
    out = []
    for p in points:
        x, y = float(p[x_key]), float(p[y_key])
        hx = "high" if x >= x_cutoff else "low"
        hy = "high" if y >= y_cutoff else "low"
        out.append({**p, "quadrant": f"{hx}_{hy}"})
    return out


def derive_kwic(tokens: list[str], keyword: str, window: int = 10) -> list[dict[str, Any]]:
    """Align keyword centrally with <=window tokens on each side without inventing context."""
    needle = keyword.casefold()
    hits = []
    for i, tok in enumerate(tokens):
        if tok.casefold() == needle:
            left = tokens[max(0, i - window) : i]
            right = tokens[i + 1 : i + 1 + window]
            hits.append({"offset": i, "left": " ".join(left), "keyword": tok, "right": " ".join(right)})
    return hits


def derive_view_data(
    view_id: int, dataset: Dataset, parameters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Dispatch deterministic server-side derivations for any view plan."""
    params = parameters or {}
    rows = dataset.rows
    if view_id == 7 and params.get("weights"):
        return derive_decision_matrix(
            rows, params["weights"], directions=params.get("directions"), bounds=params.get("bounds")
        )
    if view_id == 20 and len(rows) > 0:
        # Dense ranks per period
        ranked_input = [
            (str(r.get("entity", r.get("label", i))), Decimal(str(r.get("value", 0))))
            for i, r in enumerate(rows)
            if r.get("value") is not None
        ]
        return {"ranks": compute_dense_ranks(ranked_input)}
    if view_id == 99 and rows:
        pts = [
            (str(r.get("category", r.get("label", i))), float(r.get("value", 0)))
            for i, r in enumerate(rows)
            if r.get("value") is not None
        ]
        return derive_pareto(pts, float(params.get("threshold_pct", 80.0)))
    if view_id == 38 and rows:
        pts = [
            (str(r.get("category", r.get("label", i))), float(r.get("value", 0)))
            for i, r in enumerate(rows)
            if r.get("value") is not None
        ]
        return derive_waffle(pts)
    if view_id == 41 and rows:
        vals = [float(r["value"]) for r in rows if r.get("value") is not None]
        return derive_histogram(vals)
    if view_id == 42 and rows:
        vals = [float(r["value"]) for r in rows if r.get("value") is not None]
        return derive_boxplot(vals)
    if view_id == 47 and rows:
        vals = [float(r["value"]) for r in rows if r.get("value") is not None]
        return {"cdf": derive_cdf(vals)}
    return {"rows": rows}
