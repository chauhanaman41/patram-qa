"""Isolated and cumulative oracle replay first-failure attribution across all 8 checkpoints (C17)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

REPLAY_CHECKPOINTS = [
    "geometry_and_parse",
    "projection_and_chunking",
    "translation_and_plan",
    "candidate_retrieval",
    "rerank_and_expansion",
    "verification_and_computation",
    "gate",
    "localization_and_presentation",
]


def attribute_failures(
    original_ok: bool,
    injected_faults: dict[str, bool],
    *,
    isolated_replay_fn: Callable[[str], bool] | None = None,
    cumulative_replay_fn: Callable[[list[str]], bool] | None = None,
) -> dict[str, Any]:
    """Identify primary first-failure checkpoint AND retain all co-occurring failures (oracle excluded from prod)."""
    if original_ok and not any(injected_faults.values()):
        return {
            "primary_failure": None,
            "co_failures": [],
            "recovered_isolated": [],
            "cumulative_recovered_at": None,
            "oracle_only": True,
        }

    failed_stages = [st for st in REPLAY_CHECKPOINTS if injected_faults.get(st)]
    primary = failed_stages[0] if failed_stages else None
    co_failures = failed_stages[1:] if len(failed_stages) > 1 else []

    recovered_isolated: list[str] = []
    if isolated_replay_fn is not None:
        for st in REPLAY_CHECKPOINTS:
            if isolated_replay_fn(st):
                recovered_isolated.append(st)

    cumulative_recovered_at: str | None = None
    if cumulative_replay_fn is not None:
        prefix: list[str] = []
        for st in REPLAY_CHECKPOINTS:
            prefix.append(st)
            if cumulative_replay_fn(prefix):
                cumulative_recovered_at = st
                break

    return {
        "primary_failure": primary,
        "co_failures": co_failures,
        "all_failed_stages": failed_stages,
        "recovered_isolated": recovered_isolated,
        "cumulative_recovered_at": cumulative_recovered_at,
        "oracle_only": True,
    }
