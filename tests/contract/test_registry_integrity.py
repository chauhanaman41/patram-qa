"""Verify 100-view YAML registry matches guide 08 completeness obligations."""

from __future__ import annotations

from pathlib import Path

from patram_qa.contracts.views import Dataset, DatasetField, FieldRole, FieldType
from patram_qa.presentation.rank_views import load_registry_specs, rank_views


def test_registry_has_all_100_consecutive_ids() -> None:
    specs = load_registry_specs("packages/visuals/registry")
    ids = [int(s["id"]) for s in specs]
    assert ids == list(range(1, 101))
    renderers = [s["renderer"] for s in specs]
    assert len(set(renderers)) == 100
    for s in specs:
        pad = f"{int(s['id']):03d}"
        assert (Path("packages/visuals/fixtures") / pad / "valid.json").exists()
        assert (Path("packages/visuals/fixtures") / pad / "invalid.json").exists()
        assert (Path("packages/visuals/fixtures") / pad / "expected.json").exists()


def test_geo_and_placeholder_views_are_ineligible() -> None:
    ds = Dataset(
        id="geo-check",
        row_count=3,
        fields=[
            DatasetField(key="geo_code", semantic_type=FieldType.CATEGORY, role=FieldRole.GEO_CODE),
            DatasetField(key="lat", semantic_type=FieldType.DECIMAL, role=FieldRole.LAT),
            DatasetField(key="lon", semantic_type=FieldType.DECIMAL, role=FieldRole.LON),
            DatasetField(key="weight", semantic_type=FieldType.DECIMAL, role=FieldRole.WEIGHT),
            DatasetField(key="value", semantic_type=FieldType.DECIMAL, role=FieldRole.MEASURE),
        ],
        rows=[
            {"geo_code": "PB", "lat": 30.7, "lon": 76.7, "weight": 1, "value": 58},
            {"geo_code": "KL", "lat": 9.9, "lon": 76.2, "weight": 2, "value": 42},
            {"geo_code": "MH", "lat": 19.0, "lon": 72.8, "weight": 3, "value": 90},
        ],
    )
    by_id = {d.id: d for d in rank_views(ds, intent="geo")}
    for vid in range(79, 87):
        desc = by_id[vid]
        assert desc.eligible is False, f"View {vid} should be ineligible"
        assert desc.missing_fields and len(desc.missing_fields[0]) > 10
