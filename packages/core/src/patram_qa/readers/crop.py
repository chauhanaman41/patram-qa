"""Detail crop planner (300 DPI default, 400 DPI retry, 24pt pad, tiled wide/tall tables)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.evidence import Region, RegionKind

_DENSE_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_SUPERSCRIPT_RE = re.compile(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]|\[\d+\]")


@dataclass(frozen=True)
class CropRequest:
    region_id: str
    box: NormalizedBox
    dpi: int
    reason: str
    pad_pt: float = 24.0
    context_region_ids: list[str] = field(default_factory=list)
    tile_index: int = 0
    tile_count: int = 1


def plan_crops(
    regions: list[Region],
    *,
    geometry_table_proposals: list[NormalizedBox] | None = None,
    geometry_chart_proposals: list[NormalizedBox] | None = None,
    conflict_region_ids: set[str] | None = None,
    overview_dpi: int = 120,
    crop_dpi: int = 300,
    pad_pt: float = 24.0,
) -> list[CropRequest]:
    """Schedule 300 DPI detail crops on tables, charts, tiny glyphs (<12px), dense numbers, superscripts, and conflicts."""
    requests: list[CropRequest] = []
    conflicts = conflict_region_ids or set()
    context_ids = [
        str(r.id)
        for r in regions
        if r.kind
        in {
            RegionKind.TITLE,
            RegionKind.HEADING,
            RegionKind.CAPTION,
            RegionKind.LEGEND,
            RegionKind.FOOTNOTE,
            RegionKind.NOTE,
        }
        and not r.is_repeated_furniture
    ]

    covered_boxes: list[NormalizedBox] = []
    for r in regions:
        box = r.polygon.bbox()
        avg_font_pt = float(r.metadata.get("avg_font_pt", 10.0))
        glyph_px = avg_font_pt * (overview_dpi / 72.0)
        reasons: list[str] = []
        if r.kind == RegionKind.TABLE:
            reasons.append("table")
        elif r.kind == RegionKind.CHART:
            reasons.append("chart")
        elif r.kind == RegionKind.FIGURE:
            reasons.append("figure")
        if glyph_px < 12.0 and r.raw_text.strip():
            reasons.append("tiny_glyph")
        if len(_DENSE_NUM_RE.findall(r.raw_text)) >= 4:
            reasons.append("dense_numbers")
        if _SUPERSCRIPT_RE.search(r.raw_text):
            reasons.append("superscript")
        if str(r.id) in conflicts:
            reasons.append("conflict")
        if reasons:
            requests.append(
                CropRequest(
                    region_id=str(r.id),
                    box=box,
                    dpi=crop_dpi,
                    reason=",".join(reasons),
                    pad_pt=pad_pt,
                    context_region_ids=context_ids,
                )
            )
            covered_boxes.append(box)

    # Include independent geometry-detected regions even if overview missed them (C02).
    for idx, prop in enumerate(geometry_table_proposals or []):
        if not any(prop.iou(cb) >= 0.5 for cb in covered_boxes):
            requests.append(
                CropRequest(
                    region_id=f"geom_table_{idx}",
                    box=prop,
                    dpi=crop_dpi,
                    reason="geometry_table_proposal",
                    pad_pt=pad_pt,
                    context_region_ids=context_ids,
                )
            )
    for idx, prop in enumerate(geometry_chart_proposals or []):
        if not any(prop.iou(cb) >= 0.5 for cb in covered_boxes):
            requests.append(
                CropRequest(
                    region_id=f"geom_chart_{idx}",
                    box=prop,
                    dpi=crop_dpi,
                    reason="geometry_chart_proposal",
                    pad_pt=pad_pt,
                    context_region_ids=context_ids,
                )
            )
    return requests
