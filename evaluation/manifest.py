"""Public benchmark adapters and exact dataset manifest contracts (gold isolated from serving)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BenchmarkRecord:
    question_id: str
    pair_id: str
    family_id: str
    split: str
    source_version_hashes: list[str]
    query: str
    language: str
    code_mix: bool
    modality: str
    answerability: str  # answerable | absent | conflict | ambiguous | incomplete
    negative_type: str | None = None
    distractor_anchor: str | None = None
    changed_constraint: str | None = None
    gold_answers: list[str] = field(default_factory=list)
    gold_evidence_sets: list[list[str]] = field(default_factory=list)
    required_qualifiers: list[str] = field(default_factory=list)
    expected_view_family: str | None = None
    reviewers: list[str] = field(default_factory=list)


def validate_negative_matrix(records: list[BenchmarkRecord]) -> dict[str, Any]:
    """Verify guide 09 / C18 180-pair x 9-language (3,240-query) matrix invariants."""
    errors: list[str] = []
    seen_qids: set[str] = set()
    cells: dict[tuple[str, str, str], dict[str, int]] = {}
    pairs_by_id: dict[str, list[BenchmarkRecord]] = {}
    family_splits: dict[str, set[str]] = {}

    for r in records:
        if r.question_id in seen_qids:
            errors.append(f"duplicate_question_id:{r.question_id}")
        seen_qids.add(r.question_id)
        pairs_by_id.setdefault(r.pair_id, []).append(r)
        family_splits.setdefault(r.family_id, set()).add(r.split)
        if len(r.reviewers) < 2:
            errors.append(f"missing_reviewers:{r.question_id}")
        if r.answerability == "absent":
            key = (r.modality, r.negative_type or "unspecified", r.language)
            cells.setdefault(key, {"pos": 0, "neg": 0})["neg"] += 1
        elif r.answerability == "answerable":
            key = (r.modality, r.negative_type or "unspecified", r.language)
            cells.setdefault(key, {"pos": 0, "neg": 0})["pos"] += 1

    for fam, sps in family_splits.items():
        if len(sps) > 1:
            errors.append(f"family_leakage:{fam}:{sorted(sps)}")

    incomplete_cells = [k for k, v in cells.items() if v["pos"] != 10 or v["neg"] != 10]
    if len(pairs_by_id) != 180:
        errors.append(f"pair_count:{len(pairs_by_id)}!=180")
    if len(cells) != 162:
        errors.append(f"cell_count:{len(cells)}!=162")
    if len(records) != 3240:
        errors.append(f"query_count:{len(records)}!=3240")
    if incomplete_cells:
        errors.append(f"unbalanced_cells:{len(incomplete_cells)}")

    return {
        "valid": len(errors) == 0,
        "unique_pairs": len(pairs_by_id),
        "cell_count": len(cells),
        "total_queries": len(records),
        "errors": errors,
    }


def load_manifest_digest(path: Path | str) -> str:
    raw = Path(path).read_bytes()
    return hashlib.sha256(raw).hexdigest()


def save_gold_isolated(records: list[BenchmarkRecord], gold_path: Path | str) -> None:
    p = Path(gold_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r.__dict__, ensure_ascii=False) + "\n")
