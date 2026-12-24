"""Hard claim verification gate (slots, anchors, scope conflicts, exactness vs estimated precision)."""

from __future__ import annotations

from dataclasses import dataclass, field

from patram_qa.contracts.evidence import Claim, PointExactness, Value
from patram_qa.contracts.query import QueryPlan


@dataclass(frozen=True)
class VerificationResult:
    hard_valid: bool
    matched_slots: list[str] = field(default_factory=list)
    conflicting_slots: list[str] = field(default_factory=list)
    reason_code: str = "supported"


def hard_gate_claim(
    plan: QueryPlan,
    claim: Claim,
    *,
    value: Value | None = None,
    resolved_anchor_ids: set[str] | None = None,
    has_unresolved_footnote: bool = False,
) -> VerificationResult:
    """Hard gate before statistical scoring; similarity can NEVER override a slot or anchor failure (C13)."""
    matched: list[str] = []
    conflicts: list[str] = []

    if not claim.anchor_ids:
        return VerificationResult(False, matched, ["anchors"], "missing_anchors")

    if resolved_anchor_ids is not None:
        unresolved = [str(a) for a in claim.anchor_ids if str(a) not in resolved_anchor_ids]
        if unresolved:
            return VerificationResult(False, matched, ["unresolved_anchors"], "unresolved_anchor_pointer")

    if has_unresolved_footnote:
        return VerificationResult(False, matched, ["footnote"], "unresolved_footnote_marker")

    if claim.status.value in {"disputed", "unreadable"}:
        return VerificationResult(False, matched, ["status"], f"claim_{claim.status.value}")

    # Entity matching (case-insensitive exact match on canonical entity)
    if plan.entities:
        claim_ent = str(claim.scope.get("entity", claim.subject_id)).casefold()
        if any(e.casefold() == claim_ent for e in plan.entities):
            matched.append("entity")
        else:
            conflicts.append("entity")

    # Metric matching
    if plan.metric:
        claim_metric = str(claim.scope.get("metric", claim.predicate)).casefold()
        if plan.metric.casefold() == claim_metric or plan.metric.casefold() in claim_metric:
            matched.append("metric")
        else:
            conflicts.append("metric")

    # Period matching (exact fiscal year/label)
    if plan.periods:
        wanted_periods = {p.label.upper().replace(" ", "") for p in plan.periods}
        claim_period = str(claim.scope.get("period", "")).upper().replace(" ", "")
        if claim_period and (
            claim_period in wanted_periods
            or any(wp.replace("FY", "") == claim_period.replace("FY", "") for wp in wanted_periods)
        ):
            matched.append("period")
        else:
            conflicts.append("period")

    # Exact identifier matching
    if plan.exact_codes:
        claim_code = str(claim.scope.get("code", ""))
        if claim_code in set(plan.exact_codes):
            matched.append("exact_code")
        else:
            conflicts.append("exact_code")

    # Unit check (explicit mismatch blocks)
    if plan.unit and (not value or not value.unit):
        conflicts.append("unit_missing")
    elif plan.unit and value and value.unit:
        if plan.unit.casefold() == value.unit.casefold() or plan.unit.casefold() in value.unit.casefold():
            matched.append("unit")
        else:
            conflicts.append("unit")

    # Exclusions / scope conflict check
    for excl in plan.exclusions:
        if excl.casefold() in [q.casefold() for q in claim.qualifiers]:
            conflicts.append(f"exclusion:{excl}")

    # Estimated chart point cannot satisfy exact-value request
    if plan.precision_requirement == "exact" and value and value.exactness != PointExactness.EXACT:
        conflicts.append("precision_estimated")

    if conflicts:
        return VerificationResult(False, matched, conflicts, f"slot_mismatch:{','.join(conflicts)}")
    return VerificationResult(True, matched, [], "hard_valid")
