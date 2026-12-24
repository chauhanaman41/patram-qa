"""Training manifest validation, config checks, and target task budget verification."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

REQUIRED_EXAMPLE_KEYS = {
    "sample_id",
    "family_id",
    "rights_ref",
    "split",
    "task",
    "language",
    "image_digests",
    "page_refs",
    "crop_transforms",
    "prompt_version",
    "input_context",
    "target_json",
    "target_anchor_ids",
    "review_status",
    "difficulty_tags",
}


def validate_training_config(config_path: Path | str = "configs/training.yaml") -> dict[str, Any]:
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    lora = cfg.get("lora", {})
    assert lora.get("freeze_vision_tower") is True, "Vision tower must remain frozen"
    assert lora.get("freeze_adapter") is True, "Projector/adapter must remain frozen"
    assert lora.get("freeze_embeddings") is True, "Embeddings must remain frozen"
    assert lora.get("freeze_lm_head") is True, "LM head must remain frozen"
    assert lora.get("qv_slices_only") is True, "LoRA must target Q and V slices only on fused qkv_proj"
    return {
        "status": "valid",
        "model_id": cfg["model_id"],
        "revision": cfg["revision"],
        "rank": lora["rank"],
        "alpha": lora["alpha"],
    }


def validate_jsonl_manifest(jsonl_path: Path | str) -> dict[str, Any]:
    examples = [
        json.loads(line) for line in Path(jsonl_path).read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    errors: list[str] = []
    seen_ids: set[str] = set()
    for i, ex in enumerate(examples):
        missing = REQUIRED_EXAMPLE_KEYS - set(ex.keys())
        if missing:
            errors.append(f"row_{i}_missing:{sorted(missing)}")
        sid = str(ex.get("sample_id", ""))
        if sid in seen_ids:
            errors.append(f"duplicate_sample_id:{sid}")
        seen_ids.add(sid)
    return {"count": len(examples), "errors": errors, "valid": len(errors) == 0}
