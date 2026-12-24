"""Footnote resolution guard blocking claims with unresolved scope markers."""

from __future__ import annotations

from patram_qa.contracts.evidence import Claim


def verify_footnote_coverage(claim: Claim, unresolved_markers_by_region: set[str]) -> tuple[bool, list[str]]:
    blocked = [m for m in unresolved_markers_by_region if m.startswith(f"{claim.primary_region_id}:")]
    return len(blocked) == 0, blocked
