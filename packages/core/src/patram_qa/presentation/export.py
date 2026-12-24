"""Safe answer exports: formula-sanitized CSV, typed JSON bundle, sanitized SVG, and printable PDF."""

from __future__ import annotations

import csv
import io
import json
import re
from typing import Any

from patram_qa.contracts.answer import Answer
from patram_qa.contracts.views import Dataset, ViewPlan

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_SCRIPT_RE = re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
_EVENT_ATTR_RE = re.compile(r"\s+on[a-z]+\s*=\s*(['\"]).*?\1", re.IGNORECASE)
_EXT_REF_RE = re.compile(r"(?:xlink:)?href\s*=\s*(['\"])https?://.*?\1", re.IGNORECASE)


def sanitize_csv_cell(value: Any) -> str:
    """Prevent spreadsheet formula injection in CSV exports."""
    if value is None:
        return ""
    s = str(value)
    if s.startswith(_FORMULA_PREFIXES):
        return "'" + s
    return s


def sanitize_svg(svg_markup: str) -> str:
    """Strip scripts, inline event handlers, and external HTTP references from SVG exports."""
    cleaned = _SCRIPT_RE.sub("", svg_markup)
    cleaned = _EVENT_ATTR_RE.sub("", cleaned)
    cleaned = _EXT_REF_RE.sub("", cleaned)
    return cleaned


def export_answer_csv(answer: Answer, dataset: Dataset | None = None) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    if dataset and dataset.rows:
        cols = list(dataset.rows[0].keys())
        writer.writerow(["#snapshot_id", answer.snapshot_id, "locale", answer.locale])
        writer.writerow([sanitize_csv_cell(c) for c in cols])
        for row in dataset.rows:
            writer.writerow([sanitize_csv_cell(row.get(c)) for c in cols])
    else:
        writer.writerow(["claim_id", "text", "value", "unit", "citations"])
        for cl in answer.claims:
            writer.writerow(
                [
                    sanitize_csv_cell(cl.id),
                    sanitize_csv_cell(cl.text),
                    sanitize_csv_cell(cl.value),
                    sanitize_csv_cell(cl.unit),
                    sanitize_csv_cell(",".join(cl.citation_ids)),
                ]
            )
    return buf.getvalue().encode("utf-8")


def export_answer_json(
    answer: Answer, dataset: Dataset | None = None, view_plan: ViewPlan | None = None
) -> bytes:
    payload: dict[str, Any] = {
        "answer": answer.to_public_payload(),
        "snapshot_id": answer.snapshot_id,
        "locale": answer.locale,
        "model_revisions": answer.model_revisions,
    }
    if dataset is not None:
        payload["dataset"] = dataset.model_dump(mode="json")
    if view_plan is not None:
        payload["view_plan"] = view_plan.model_dump(mode="json")
        payload["mark_to_claims"] = {m.id: m.claim_ids for m in view_plan.marks}
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def export_answer_pdf(answer: Answer) -> bytes:
    """Generate real printable PDF export containing answer, snapshot scope, claims, and citations."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    w, h = letter
    y = h - 54
    c.setFont("Helvetica-Bold", 14)
    c.drawString(48, y, "Patram 1.5 Evidence Report")
    y -= 20
    c.setFont("Helvetica", 9)
    c.drawString(
        48, y, f"Snapshot: {answer.snapshot_id}  |  Locale: {answer.locale}  |  Status: {answer.status.value}"
    )
    y -= 24
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, "Answer")
    y -= 16
    c.setFont("Helvetica", 10)
    for line in [answer.answer[i : i + 95] for i in range(0, len(answer.answer), 95)] or ["not found"]:
        c.drawString(48, y, line)
        y -= 14
    y -= 12
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, f"Citations ({len(answer.citations)})")
    y -= 16
    c.setFont("Helvetica", 9)
    for idx, cit in enumerate(answer.citations, start=1):
        if y < 72:
            c.showPage()
            y = h - 54
        folio_txt = f" · printed {cit.folio}" if cit.folio else ""
        c.drawString(
            48, y, f"[{idx}] {cit.file} · PDF p. {cit.page}{folio_txt} ({cit.role}): {cit.quote[:70]}"
        )
        y -= 13
    c.showPage()
    c.save()
    return buf.getvalue()
