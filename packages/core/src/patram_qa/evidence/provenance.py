"""Character-range provenance pointers from projected formats back to canonical leaf IDs."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LeafPointer:
    start: int
    end: int
    leaf_id: str
    page_number: int
    header_path: list[str]
    raw_value: str
    unit: str | None = None
    note_ids: list[str] = field(default_factory=list)
    context_ids: list[str] = field(default_factory=list)


def resolve_projected_range(pointers: list[LeafPointer], start: int, end: int) -> list[LeafPointer]:
    """Return ordered leaf pointers covering the projected character range [start, end)."""
    return [p for p in pointers if p.start < end and p.end > start]
