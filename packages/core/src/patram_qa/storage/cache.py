"""Content-addressed derivative cache keyed by digest, page, crop, model, adapter, prompt, DPI, schema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from patram_qa.contracts.common import canonical_digest


class ContentCache:
    def __init__(self, root: Path | str = "var/cache/derivatives") -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def build_key(
        *,
        source_digest: str,
        page_index: int,
        crop_geometry: str = "full",
        model_revision: str = "native",
        adapter_revision: str = "none",
        prompt_revision: str = "v1",
        processor_version: str = "v1",
        dpi: int = 120,
        schema_version: str = "v1",
    ) -> str:
        return canonical_digest(
            {
                "source_digest": source_digest,
                "page_index": page_index,
                "crop_geometry": crop_geometry,
                "model_revision": model_revision,
                "adapter_revision": adapter_revision,
                "prompt_revision": prompt_revision,
                "processor_version": processor_version,
                "dpi": dpi,
                "schema_version": schema_version,
            }
        )

    def get(self, namespace: str, key: str) -> dict[str, Any] | None:
        p = self.root / namespace / f"{key}.json"
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def set(self, namespace: str, key: str, value: dict[str, Any]) -> None:
        p = self.root / namespace / f"{key}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True), encoding="utf-8")
