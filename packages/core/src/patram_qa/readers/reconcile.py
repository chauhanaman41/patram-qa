"""Reconciliation of independent overview, crop, and retry reads."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from patram_qa.contracts.evidence import ClaimStatus


def _normalize_token(v: str | None) -> str:
    if v is None:
        return ""
    return re.sub(r"[\s,₹$€£]+", "", v.strip().casefold())


@dataclass(frozen=True)
class ReconciledValue:
    status: ClaimStatus
    accepted_value: str | None
    key_tuple: tuple[str, ...]
    needs_retry_400dpi: bool
    rejected_candidates: list[dict[str, Any]] = field(default_factory=list)
    reason: str = ""


def reconcile_observations(
    observations: list[dict[str, Any]],
    *,
    retry_attempted: bool = False,
) -> ReconciledValue:
    """Reconcile by entity, header path, period, unit, scale, exclusion, and value."""
    if not observations:
        return ReconciledValue(ClaimStatus.UNREADABLE, None, (), False, reason="no_observations")

    tuples: list[tuple[tuple[str, ...], str, dict[str, Any]]] = []
    for obs in observations:
        key = (
            _normalize_token(obs.get("entity")),
            _normalize_token(obs.get("header_path")),
            _normalize_token(obs.get("period")),
            _normalize_token(obs.get("unit")),
            _normalize_token(str(obs.get("scale", "1"))),
            _normalize_token(obs.get("exclusion")),
            _normalize_token(obs.get("value")),
        )
        tuples.append((key, str(obs.get("value", "")), obs))

    unique_keys = {k for k, _, _ in tuples}
    if len(unique_keys) == 1:
        first_key, first_val, _ = tuples[0]
        if not first_val or first_val.lower() in {"null", "unreadable", "n/a"}:
            return ReconciledValue(
                ClaimStatus.UNREADABLE, None, first_key, not retry_attempted, reason="unreadable_value"
            )
        return ReconciledValue(ClaimStatus.SUPPORTED, first_val, first_key, False, reason="exact_agreement")

    if not retry_attempted:
        return ReconciledValue(
            ClaimStatus.DISPUTED,
            None,
            tuples[0][0],
            True,
            rejected_candidates=[o for _, _, o in tuples],
            reason="conflict_schedule_400dpi_retry",
        )
    return ReconciledValue(
        ClaimStatus.DISPUTED,
        None,
        tuples[0][0],
        False,
        rejected_candidates=[o for _, _, o in tuples],
        reason="unresolved_conflict_after_retry",
    )
