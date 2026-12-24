"""100-view registry loader, guide 08 scoring router, and strict ViewPlan validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.views import Dataset, Mark, ViewDescriptor, ViewPlan

from .derive import derive_view_data
from .validate import descriptor_from_spec, validate_view_eligibility

COMPLEX_RESTRICTED_IDS = frozenset(
    {
        7,
        18,
        21,
        22,
        28,
        29,
        30,
        31,
        37,
        43,
        46,
        48,
        50,
        55,
        56,
        57,
        58,
        61,
        72,
        76,
        82,
        84,
        85,
        86,
        90,
        96,
        98,
        100,
    }
)

_PRIORITY_BY_INTENT: dict[str, int] = {
    "lookup": 95,
    "rollup": 2,
    "compare": 17,
    "rank": 11,
    "trend": 23,
    "diff": 9,
    "distribution": 41,
    "correlation": 51,
    "process": 59,
    "hierarchy": 69,
    "geo": 79,
    "timeline": 87,
    "concordance": 93,
}


def load_registry_specs(registry_dir: Path | str = "packages/visuals/registry") -> list[dict[str, Any]]:
    root = Path(registry_dir)
    if not root.exists():
        raise FileNotFoundError(f"Visual registry directory not found: {root}")
    specs: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    for p in sorted(root.glob("*.yaml")):
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
        vid = int(data["id"])
        if vid in seen_ids:
            raise ValueError(f"Duplicate view ID in registry: {vid}")
        seen_ids.add(vid)
        specs.append(data)
    specs.sort(key=lambda s: int(s["id"]))
    return specs


def rank_views(
    dataset: Dataset,
    *,
    intent: str = "lookup",
    explicit_view_id: int | None = None,
    registry_dir: Path | str = "packages/visuals/registry",
) -> list[ViewDescriptor]:
    """Score all 100 catalog entries using guide 08 formula (+50/+25/+20/+15/+10/+5/-25/-20)."""
    specs = load_registry_specs(registry_dir)
    descriptors: list[ViewDescriptor] = []
    preferred_id = _PRIORITY_BY_INTENT.get(intent, 1)

    for spec in specs:
        vid = int(spec["id"])
        score = 0.0
        reasons: list[str] = []
        intents = [i.casefold() for i in spec.get("intents", [])]
        if vid == explicit_view_id:
            score += 200.0
            reasons.append("explicit_request")
        elif intent.casefold() in intents:
            score += 50.0
            reasons.append("exact_intent")
        elif any(intent.casefold() in x for x in intents):
            score += 25.0
            reasons.append("related_intent")
        if vid == preferred_id:
            score += 15.0
            reasons.append("guide08_priority_default")
        if 1 <= dataset.row_count <= 30:
            score += 10.0
            reasons.append("fits_viewport")
        elif dataset.row_count > 30 and spec.get("family") in {"comparison", "tables"}:
            score -= 25.0
            reasons.append("pagination_penalty")
        if vid in COMPLEX_RESTRICTED_IDS and vid != explicit_view_id and intent.casefold() not in intents:
            score -= 100.0
            reasons.append("restricted_complex_requires_explicit_intent")
        desc = descriptor_from_spec(spec, dataset, score=score, reasons=reasons)
        descriptors.append(desc)

    descriptors.sort(key=lambda d: (-int(d.eligible), -d.score, 0 if d.id == preferred_id else 1, d.id))
    return descriptors


def validate_and_build_view_plan(
    dataset: Dataset,
    *,
    view_id: int,
    dataset_digest: str,
    revision: int = 1,
    parameters: dict[str, Any] | None = None,
    registry_dir: Path | str = "packages/visuals/registry",
) -> ViewPlan:
    if dataset.digest and dataset_digest != dataset.digest:
        raise ApiError(409, "stale_dataset_digest", "Provided dataset_digest does not match pinned dataset")
    specs = {int(s["id"]): s for s in load_registry_specs(registry_dir)}
    if view_id not in specs:
        raise ApiError(404, "view_not_found", f"View ID {view_id} is not in the 100-view registry")
    spec = specs[view_id]
    ok, missing = validate_view_eligibility(spec, dataset, parameters=parameters)
    if not ok:
        alts = [d.id for d in rank_views(dataset, registry_dir=registry_dir) if d.eligible][:3]
        raise ApiError(
            422,
            "unsupported_view",
            f"View {view_id} ({spec['name']}) requires missing inputs: {', '.join(missing)}",
            fields={"missing_fields": missing, "alternatives": alts},
        )
    derived = derive_view_data(view_id, dataset, parameters=parameters)
    marks: list[Mark] = []
    for idx, row in enumerate(dataset.rows):
        rid = str(row.get("row_id", f"r{idx}"))
        marks.append(
            Mark(
                id=f"m{idx + 1}",
                role="datum",
                row_ids=[rid],
                claim_ids=dataset.row_claim_ids.get(rid, []),
                value=row.get("value"),
                label=str(row.get("label", row.get("entity", rid))),
            )
        )
    return ViewPlan(
        id=view_id,
        revision=revision,
        dataset_id=dataset.id,
        dataset_digest=dataset.digest or dataset.compute_digest(),
        renderer=str(spec["renderer"]),
        bindings={f.role.value: f.key for f in dataset.fields},
        parameters=dict(parameters or {}),
        derived_data=derived,
        marks=marks,
        summary=f"{spec['name']} for {dataset.row_count} verified record(s).",
        reason="validated_binding",
    )
