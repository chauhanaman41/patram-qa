"""Generate reviewed challenge fixture manifests under tests/challenges/C01..C18."""

from __future__ import annotations

import json
from pathlib import Path

CHALLENGES = [
    ("C01", "M4", "Format projection round-trip identity"),
    ("C02", "M3-M4", "Whole-page blur, 300 DPI crop & 400 DPI retry dispute"),
    ("C03", "M4", "Crop links title/unit/legend/footnote context"),
    ("C04", "M4", "Reading order, spanning table & repeated furniture suppression"),
    ("C05", "M4", "Structural chunking & oversized non-standalone locator"),
    ("C06", "M5", "Child precision, parent context & 28,672 token budget packing"),
    ("C07", "M5", "Exact identifier recall (AB-007 vs AB-07 vs AB-007A)"),
    ("C08", "M4-M6", "Table summary + structured row execution excluding subtotals"),
    ("C09", "M3-M6", "Chart axis calibration & interval-safe comparisons"),
    ("C10", "M5", "Indic inflection parity across 5 scripts & unknown stem rejection"),
    ("C11", "M5", "Code mixing, transliteration & acronym protection"),
    ("C12", "M5-M6", "Translation polarity, role-order & unit drift validation"),
    ("C13", "M6", "Near-miss slot mutation hard gate"),
    ("C14", "M6", "Calibrated gate with single bounded rescue"),
    ("C15", "M2-M6", "Physical page vs printed folio provenance"),
    ("C16", "M6-M7", "Exact 'not found' contract across all 9 locales"),
    ("C17", "M9-M11", "Isolated & cumulative oracle replay attribution"),
    ("C18", "M9-M11", "180-pair x 9-language (3,240-query) negative matrix validation"),
]


def main() -> None:
    root = Path("tests/challenges")
    root.mkdir(parents=True, exist_ok=True)
    for cid, milestone, desc in CHALLENGES:
        d = root / cid
        d.mkdir(parents=True, exist_ok=True)
        (d / "manifest.json").write_text(
            json.dumps(
                {
                    "challenge_id": cid,
                    "milestone": milestone,
                    "description": desc,
                    "test_module": "tests/challenges/test_all_challenges.py",
                    "test_prefix": f"test_{cid}_",
                    "status": "pending",
                    "reviewer": "automated_regression",
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    print(f"Created {len(CHALLENGES)} challenge manifests.")


if __name__ == "__main__":
    main()
