"""Exact digest and family-level deduplication before split creation."""

from __future__ import annotations

from typing import Any


def dedupe_examples(examples: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    seen_key: set[tuple[str, str, tuple[str, ...]]] = set()
    kept: list[dict[str, Any]] = []
    dropped: list[str] = []
    for ex in examples:
        key = (
            str(ex.get("task", "")),
            str(ex.get("input_context", "")),
            tuple(sorted(ex.get("image_digests", []))),
        )
        if key in seen_key:
            dropped.append(str(ex.get("sample_id", "")))
            continue
        seen_key.add(key)
        kept.append(ex)
    return kept, dropped
