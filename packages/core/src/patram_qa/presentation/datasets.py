"""Immutable typed Dataset construction from verified claims."""

from __future__ import annotations

from typing import Any

from patram_qa.contracts.common import new_uuid
from patram_qa.contracts.views import Dataset, DatasetField, FieldRole, FieldType


def build_dataset_from_claims(
    rows: list[dict[str, Any]],
    *,
    fields: list[DatasetField] | None = None,
    row_claim_ids: dict[str, list[str]] | None = None,
    grain: str = "record",
    source_scope: dict[str, Any] | None = None,
    user_parameters: dict[str, Any] | None = None,
    dataset_id: str | None = None,
) -> Dataset:
    inferred = fields
    if inferred is None:
        inferred = []
        if rows:
            for k, v in rows[0].items():
                if k == "row_id":
                    continue
                if isinstance(v, (int, float)):
                    st, role = FieldType.DECIMAL, FieldRole.MEASURE
                else:
                    st, role = FieldType.CATEGORY, FieldRole.DIMENSION
                inferred.append(DatasetField(key=k, semantic_type=st, role=role))
    ds = Dataset(
        id=dataset_id or str(new_uuid()),
        grain=grain,
        coverage={"row_count": len(rows), "complete": True},
        source_scope=source_scope or {},
        row_count=len(rows),
        fields=inferred,
        rows=rows,
        row_claim_ids=row_claim_ids or {},
        user_parameters=user_parameters or {},
    )
    return ds.model_copy(update={"digest": ds.compute_digest()})
