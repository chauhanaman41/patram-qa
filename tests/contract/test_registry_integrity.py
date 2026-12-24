"""Verify 100-view YAML registry matches guide 08 completeness obligations."""

from __future__ import annotations

from pathlib import Path

from patram_qa.presentation.rank_views import load_registry_specs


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
