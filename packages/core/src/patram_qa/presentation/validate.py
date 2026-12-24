"""View eligibility validator reporting exact missing roles/parameters."""

from __future__ import annotations

from typing import Any

from patram_qa.contracts.views import Dataset, ViewDescriptor


def validate_view_eligibility(
    spec: dict[str, Any],
    dataset: Dataset,
    *,
    parameters: dict[str, Any] | None = None,
) -> tuple[bool, list[str]]:
    params = parameters or {}
    missing: list[str] = []
    unavailable_reason = spec.get("unavailable_reason")
    if unavailable_reason:
        return False, [str(unavailable_reason)]
    present_roles = {f.role.value for f in dataset.fields}
    if present_roles.intersection({"entity", "time", "category"}):
        present_roles.add("dimension")
    present_types = {f.semantic_type.value for f in dataset.fields}
    for req_role in spec.get("required_roles", []):
        if req_role not in present_roles:
            missing.append(f"role:{req_role}")
    for req_type in spec.get("required_types", []):
        if req_type not in present_types:
            missing.append(f"type:{req_type}")
    for req_param in spec.get("required_parameters", []):
        if req_param not in params and req_param not in dataset.user_parameters:
            missing.append(f"parameter:{req_param}")
    min_rows = int(spec.get("min_rows", 1))
    if dataset.row_count < min_rows:
        missing.append(f"min_rows:{min_rows} (have {dataset.row_count})")
    return len(missing) == 0, missing


def descriptor_from_spec(
    spec: dict[str, Any], dataset: Dataset, *, score: float = 0.0, reasons: list[str] | None = None
) -> ViewDescriptor:
    ok, missing = validate_view_eligibility(spec, dataset)
    return ViewDescriptor(
        id=int(spec["id"]),
        name=str(spec["name"]),
        family=str(spec["family"]),
        renderer=str(spec["renderer"]),
        aliases=list(spec.get("aliases", [])),
        intents=list(spec.get("intents", [])),
        required_roles=list(spec.get("required_roles", [])),
        required_types=list(spec.get("required_types", [])),
        min_rows=int(spec.get("min_rows", 1)),
        max_rows=spec.get("max_rows"),
        restricted_complex=bool(spec.get("restricted_complex", False)),
        eligible=ok,
        missing_fields=missing,
        score=score,
        reasons=list(reasons or []),
    )
