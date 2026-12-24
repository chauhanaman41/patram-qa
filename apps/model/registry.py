"""Model registry tracking pinned Patram 1.5 snapshot and optional adapter revision."""

from __future__ import annotations

from dataclasses import dataclass

from patram_qa.readers.patram import (
    PINNED_PATRAM_REPO,
    PINNED_PATRAM_REVISION,
    PatramClientConfig,
    PatramReader,
)


@dataclass
class ModelRegistryEntry:
    model_id: str = PINNED_PATRAM_REPO
    model_revision: str = PINNED_PATRAM_REVISION
    model_root: str = "var/models/patram1.5-7b"
    adapter_revision: str | None = None

    def verify_files(self) -> bool:
        return bool(
            PatramReader(PatramClientConfig(model_root=self.model_root)).snapshot_status()["ready_files"]
        )
