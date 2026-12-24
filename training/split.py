"""Family-grouped leak-free split assignment (zero document/template/crop overlap across splits)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def verify_no_family_leakage(examples: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    family_splits: dict[str, set[str]] = defaultdict(set)
    digest_splits: dict[str, set[str]] = defaultdict(set)
    for ex in examples:
        sp = str(ex.get("split", ""))
        fam = str(ex.get("family_id", ""))
        family_splits[fam].add(sp)
        for d in ex.get("image_digests", []):
            digest_splits[str(d)].add(sp)
    errors: list[str] = []
    for fam, sps in family_splits.items():
        if len(sps) > 1:
            errors.append(f"family_leak:{fam}:{sorted(sps)}")
    for dig, sps in digest_splits.items():
        if len(sps) > 1:
            errors.append(f"image_digest_leak:{dig}:{sorted(sps)}")
    return len(errors) == 0, errors
