"""Aggregate only completed local experiments. Never publish inputs or per-question predictions."""

import json
from pathlib import Path
from typing import Any


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (FileNotFoundError, ValueError):
        return None


def summary(root: Path = Path("var/runs")) -> dict[str, Any]:
    result: dict[str, Any] = {}
    held = _load(root / "finqa-test/scores.json")
    if isinstance(held, dict) and held.get("dataset") == "FinQA test" and held.get("questions") == 1147:
        result["finqa"] = held
    chart = _load(root / "chartqa/nf4/scores.json")
    if isinstance(chart, dict) and chart.get("precision") == "nf4":
        scores = chart.get("scores", {})
        if (
            all(
                scores.get(k, {}).get("total") == n
                for k, n in [("human", 100), ("machine", 100), ("combined", 200)]
            )
            and scores["combined"]["correct"] == scores["human"]["correct"] + scores["machine"]["correct"]
        ):
            result["chart"] = chart
    for name in ["native", "local"]:
        scans = _load(root / f"scans-{name}.json")
        if isinstance(scans, dict) and len(scans.get("pages", [])) == 3 and len(scans.get("checks", [])) == 4:
            result[f"scan_{name}"] = dict(
                pages=len(scans["pages"]),
                baseline=sum(p["baseline_tokens"] for p in scans["pages"]),
                bound=sum(p["bound_rows"] for p in scans["pages"]),
                passed=sum(c["passed"] for c in scans["checks"]),
                total=len(scans["checks"]),
            )
    xlit = _load(root / "indicxlit.json")
    if isinstance(xlit, dict) and len(xlit.get("rows", [])) == 10:
        result["xlit"] = dict(exact=sum(r["exact"] for r in xlit["rows"]), total=len(xlit["rows"]))
    return result
