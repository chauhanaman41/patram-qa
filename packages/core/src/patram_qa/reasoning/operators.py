"""Allowlisted analytical operators on Decimal(38) and typed sets (no eval / arbitrary code)."""

from __future__ import annotations

import difflib
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, getcontext
from typing import Any

from patram_qa.contracts.common import decimal_to_canonical_str

getcontext().prec = 38

ALLOWLISTED_OPS = frozenset(
    {
        "lookup",
        "select",
        "filter",
        "project",
        "distinct",
        "join",
        "group",
        "count",
        "sum",
        "min",
        "max",
        "mean",
        "weighted_mean",
        "median",
        "quantile",
        "std",
        "difference",
        "ratio",
        "growth",
        "rank",
        "sort",
        "trend",
        "compare",
        "diff",
    }
)


@dataclass(frozen=True)
class OperatorResult:
    op: str
    value: Any
    unit: str | None = None
    operand_ids: list[str] = field(default_factory=list)
    formula: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def to_decimal(x: Decimal | int | float | str) -> Decimal:
    if isinstance(x, bool):
        raise ValueError("Boolean cannot be coerced to Decimal")
    return x if isinstance(x, Decimal) else Decimal(str(x))


def compute_growth_pct(earlier: Decimal, later: Decimal) -> tuple[Decimal | None, list[str]]:
    """Percent growth 100 * (later - earlier) / earlier only for strictly positive baseline."""
    if earlier <= 0:
        return None, ["zero_or_negative_baseline_growth_suppressed"]
    pct = ((later - earlier) * Decimal("100")) / earlier
    return pct, []


def compute_weighted_mean(values: list[Decimal], weights: list[Decimal]) -> Decimal:
    if len(values) != len(weights) or not values:
        raise ValueError("weighted_mean requires equal-length non-empty values and weights")
    for w in weights:
        if w < 0:
            raise ValueError("weighted_mean weights must be nonnegative")
    denom = sum(weights, Decimal("0"))
    if denom == 0:
        raise ValueError("weighted_mean denominator (sum of weights) is zero")
    return sum((v * w for v, w in zip(values, weights)), Decimal("0")) / denom


def compute_quantile_type7(values: Sequence[Decimal | float], p: float) -> float:
    """Type-7 sample quantile with linear interpolation at (n - 1) * p."""
    if not values:
        raise ValueError("Empty sample for quantile")
    if not (0.0 <= p <= 1.0):
        raise ValueError(f"Quantile p must be in [0,1], got {p}")
    s = sorted(float(v) for v in values)
    n = len(s)
    if n == 1:
        return s[0]
    h = (n - 1) * p
    lo = int(math.floor(h))
    hi = int(math.ceil(h))
    if lo == hi:
        return s[lo]
    return s[lo] + (h - lo) * (s[hi] - s[lo])


def compute_sample_std(values: Sequence[Decimal | float]) -> float:
    """Sample standard deviation with n - 1 denominator."""
    if len(values) < 2:
        raise ValueError("Sample standard deviation requires at least 2 observations")
    xs = [float(v) for v in values]
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
    return math.sqrt(var)


def compute_dense_ranks(items: list[tuple[str, Decimal]], *, descending: bool = True) -> list[dict[str, Any]]:
    """Dense ranks preserving ties (e.g. 9, 9, 7 -> ranks 1, 1, 2)."""
    sorted_items = sorted(items, key=lambda kv: (-kv[1] if descending else kv[1], kv[0]))
    out: list[dict[str, Any]] = []
    rank = 0
    prev_val: Decimal | None = None
    for key, val in sorted_items:
        if prev_val is None or val != prev_val:
            rank += 1
            prev_val = val
        out.append({"key": key, "value": decimal_to_canonical_str(val), "rank": rank})
    return out


def compute_clause_diff(
    old_clauses: list[dict[str, str]],
    new_clauses: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """Align clauses by stable ID then text similarity; distinguish insert, delete, move, and edit."""
    old_by_id = {c["id"]: (idx, c) for idx, c in enumerate(old_clauses)}
    new_by_id = {c["id"]: (idx, c) for idx, c in enumerate(new_clauses)}
    matched_ids = set(old_by_id) & set(new_by_id)
    results: list[dict[str, Any]] = []

    for cid in sorted(matched_ids):
        oi, oc = old_by_id[cid]
        ni, nc = new_by_id[cid]
        if oc.get("text", "") == nc.get("text", ""):
            kind = "moved" if oi != ni else "unchanged"
        else:
            kind = "moved_and_edited" if oi != ni else "edited"
        diff_ops = list(
            difflib.unified_diff(
                oc.get("text", "").split(),
                nc.get("text", "").split(),
                lineterm="",
            )
        )
        results.append(
            {
                "clause_id": cid,
                "change": kind,
                "old_index": oi,
                "new_index": ni,
                "old_text": oc.get("text", ""),
                "new_text": nc.get("text", ""),
                "old_effective_date": oc.get("effective_date"),
                "new_effective_date": nc.get("effective_date"),
                "token_diff": diff_ops,
            }
        )

    for cid in sorted(set(old_by_id) - matched_ids):
        oi, oc = old_by_id[cid]
        # Never mark a failed parse as deletion
        change = "parse_missing" if oc.get("parse_status") == "failed" else "deleted"
        results.append({"clause_id": cid, "change": change, "old_index": oi, "old_text": oc.get("text", "")})

    for cid in sorted(set(new_by_id) - matched_ids):
        ni, nc = new_by_id[cid]
        results.append(
            {"clause_id": cid, "change": "inserted", "new_index": ni, "new_text": nc.get("text", "")}
        )

    return results


def apply_operator(
    op: str,
    values: list[Decimal],
    *,
    operand_ids: list[str] | None = None,
    unit: str | None = None,
    weights: list[Decimal] | None = None,
    is_percent_values: bool = False,
    round_dp: int | None = None,
) -> OperatorResult:
    if op not in ALLOWLISTED_OPS:
        raise ValueError(f"Operator '{op}' is not in the allowlist")
    op_ids = list(operand_ids or [])
    warnings: list[str] = []

    if op == "lookup":
        if len(values) != 1:
            raise ValueError("lookup expects 1 value")
        res: Decimal | None = values[0]
    elif op == "count":
        res = Decimal(len(values))
    elif op == "sum":
        res = sum(values, Decimal("0"))
    elif op == "min":
        if not values:
            raise ValueError("min requires at least one value")
        res = min(values)
    elif op == "max":
        if not values:
            raise ValueError("max requires at least one value")
        res = max(values)
    elif op == "mean":
        if not values:
            raise ValueError("mean requires at least one value")
        if is_percent_values:
            warnings.append("warning_unweighted_mean_of_percentages")
        res = sum(values, Decimal("0")) / Decimal(len(values))
    elif op == "weighted_mean":
        if weights is None:
            raise ValueError("weighted_mean requires explicit weights")
        res = compute_weighted_mean(values, weights)
    elif op == "median":
        res = Decimal(str(compute_quantile_type7(values, 0.5)))
    elif op == "difference":
        if len(values) != 2:
            raise ValueError("difference expects [earlier, later]")
        res = values[1] - values[0]
        if is_percent_values:
            unit = "percentage points"
    elif op == "ratio":
        if len(values) != 2:
            raise ValueError("ratio expects [numerator, denominator]")
        if values[1] == 0:
            raise ValueError("Division by zero in ratio")
        res = values[0] / values[1]
    elif op == "growth":
        if len(values) != 2:
            raise ValueError("growth expects [earlier, later]")
        res, gwarn = compute_growth_pct(values[0], values[1])
        warnings.extend(gwarn)
        unit = "%"
    else:
        raise ValueError(f"Use specialized handler for structural operator '{op}'")

    if res is not None and round_dp is not None:
        q = Decimal("10") ** (-round_dp)
        res_str = format(res.quantize(q, rounding=ROUND_HALF_UP), "f")
    elif res is not None:
        res_str = decimal_to_canonical_str(res)
    else:
        res_str = None

    return OperatorResult(
        op=op,
        value=res_str,
        unit=unit,
        operand_ids=op_ids,
        formula={"op": op, "args": [decimal_to_canonical_str(v) for v in values], "operand_ids": op_ids},
        warnings=warnings,
    )


def execute_plan_node(node: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Safe typed relational plan execution (no arbitrary expressions)."""
    op = str(node.get("op", ""))
    if op not in ALLOWLISTED_OPS:
        raise ValueError(f"Unregistered plan operator: {op}")
    if op == "filter":
        field_name = str(node["field"])
        cmp_op = str(node.get("cmp", "eq"))
        target = node.get("value")
        out = []
        for r in rows:
            rv = r.get(field_name)
            if cmp_op == "eq" and rv == target:
                out.append(r)
            elif cmp_op == "neq" and rv != target:
                out.append(r)
            elif cmp_op == "in" and isinstance(target, (list, tuple, set, str)) and rv in target:
                out.append(r)
            elif cmp_op == "not_in" and isinstance(target, (list, tuple, set, str)) and rv not in target:
                out.append(r)
        return out
    if op == "project":
        cols = list(node.get("fields", []))
        return [{c: r.get(c) for c in cols} for r in rows]
    if op == "distinct":
        key = str(node["field"])
        seen: set[Any] = set()
        out = []
        for r in rows:
            v = r.get(key)
            if v not in seen:
                seen.add(v)
                out.append(r)
        return out
    if op == "sort":
        key = str(node["field"])
        desc = bool(node.get("desc", False))
        return sorted(rows, key=lambda r: (r.get(key) is None, r.get(key) or 0), reverse=desc)
    return rows
