"""Verify release checklist artifacts (100 views, 18 challenge manifests, model snapshot check)."""

from __future__ import annotations

import json
from pathlib import Path

from patram_qa.readers.patram import PatramClientConfig, PatramReader


def main() -> None:
    reg_count = len(list(Path("packages/visuals/registry").glob("*.yaml")))
    fix_count = len(list(Path("packages/visuals/fixtures").glob("*/valid.json")))
    ch_count = len(list(Path("tests/challenges").glob("C*/manifest.json")))
    patram = PatramReader(PatramClientConfig()).snapshot_status()
    out = {
        "registry_yamls": reg_count,
        "visual_valid_fixtures": fix_count,
        "challenge_manifests": ch_count,
        "patram_weights_ready": patram["ready_files"],
        "patram_shard_bytes": patram["shard_bytes"],
        "ok": reg_count == 100 and fix_count == 100 and ch_count == 18,
    }
    print(json.dumps(out, indent=2))
    if not out["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
