"""Real evaluation runs & measurements API (zero fabricated data)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from evaluation.summary import summary
from fastapi import APIRouter

router = APIRouter(tags=["runs"])


def _safe_load_json(path: Path) -> Any | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


@router.get("/runs")
def list_runs() -> dict[str, object]:
    """Return actual saved evaluation and smoke-check JSON artifacts from disk."""
    measurements = _safe_load_json(Path("artifacts/public/submission/measurements.json"))
    var_runs_dir = Path("var/runs")
    run_files: list[dict[str, Any]] = []
    if var_runs_dir.is_dir():
        for filename in ("docker-stack.json", "ocr.json", "smoke-nf4.json"):
            p = var_runs_dir / filename
            data = _safe_load_json(p)
            if data is not None:
                run_files.append({"id": p.stem, "filename": p.name, "summary": data})
        finqa = _safe_load_json(var_runs_dir / "finqa" / "scores.json")
        if finqa is not None:
            run_files.append({"id": "finqa-dev", "filename": "finqa/scores.json", "summary": finqa})
    return {
        "measurements": measurements,
        "experiments": summary(var_runs_dir),
        "runs": run_files,
        "has_blind_qa_scores": False,
        "note": "Only measured local/development artifacts are returned. Official blind QA scores remain outstanding.",
    }
