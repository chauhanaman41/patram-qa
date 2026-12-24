"""Evaluation protocol definitions (guide 09)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_protocol(path: Path | str) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
