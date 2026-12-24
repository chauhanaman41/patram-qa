"""Snapshot verification checks before atomic active_snapshot_id swap."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SnapshotCheckResult:
    ok: bool
    expected_pages: int
    indexed_pages: int
    chunk_count: int
    claim_count: int
    errors: list[str]


def verify_snapshot_counts(
    *,
    expected_pages: int,
    indexed_pages: int,
    chunk_count: int,
    claim_count: int,
    orphan_anchors: int = 0,
) -> SnapshotCheckResult:
    errors: list[str] = []
    if expected_pages != indexed_pages:
        errors.append(f"page_count_mismatch:{indexed_pages}!={expected_pages}")
    if expected_pages > 0 and chunk_count == 0:
        errors.append("zero_chunks_for_nonempty_snapshot")
    if orphan_anchors > 0:
        errors.append(f"orphan_anchors:{orphan_anchors}")
    return SnapshotCheckResult(
        ok=len(errors) == 0,
        expected_pages=expected_pages,
        indexed_pages=indexed_pages,
        chunk_count=chunk_count,
        claim_count=claim_count,
        errors=errors,
    )
