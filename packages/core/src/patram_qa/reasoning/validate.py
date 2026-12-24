"""Validation of typed QueryPlan constraints prior to retrieval and execution."""

from __future__ import annotations

from patram_qa.contracts.query import QueryPlan
from patram_qa.reasoning.operators import ALLOWLISTED_OPS


def validate_query_plan(plan: QueryPlan) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if plan.operation not in ALLOWLISTED_OPS:
        errors.append(f"disallowed_operator:{plan.operation}")
    if isinstance(plan.requested_view, int) and not (1 <= plan.requested_view <= 100):
        errors.append(f"invalid_view_id:{plan.requested_view}")
    for f in plan.filters:
        if f.op not in {"eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte"}:
            errors.append(f"invalid_filter_op:{f.op}")
    return len(errors) == 0, errors
