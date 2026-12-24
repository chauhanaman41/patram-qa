"""Layout proposal merging (IoU>=0.80 + normalized text), horizontal band & column segmentation."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.evidence import Edge, EdgeRelation, Region, RegionKind

_SPACE_RE = re.compile(r"\s+")
_SPANNING_THRESHOLD = 0.70
_GUTTER_MIN_WIDTH = 0.03
_GUTTER_MIN_COVERAGE = 0.60


def _norm_text(s: str) -> str:
    return _SPACE_RE.sub(" ", s.strip().casefold())


def merge_proposals(
    primary: list[Region], secondary: list[Region]
) -> tuple[list[Region], list[dict[str, Any]]]:
    """Merge only matching roles with IoU >= 0.80 and matching normalized text; keep both raw candidates."""
    merged: list[Region] = list(primary)
    conflicts: list[dict[str, Any]] = []
    for cand in secondary:
        cbox = cand.polygon.bbox()
        ctext = _norm_text(cand.raw_text)
        matched_idx: int | None = None
        for idx, base in enumerate(merged):
            bbox = base.polygon.bbox()
            iou = bbox.iou(cbox)
            if base.kind == cand.kind and iou >= 0.80 and _norm_text(base.raw_text) == ctext:
                matched_idx = idx
                merged_meta = dict(base.metadata)
                merged_meta.setdefault("merged_candidates", []).append(
                    {"provider": cand.geometry_provider, "raw_text": cand.raw_text, "iou": round(iou, 4)}
                )
                merged[idx] = base.model_copy(update={"metadata": merged_meta})
                break
            if iou >= 0.50 and _norm_text(base.raw_text) != ctext and base.kind != RegionKind.TABLE:
                conflicts.append(
                    {
                        "primary_id": str(base.id),
                        "secondary_id": str(cand.id),
                        "iou": round(iou, 4),
                        "primary_provider": base.geometry_provider,
                        "secondary_provider": cand.geometry_provider,
                    }
                )
        if matched_idx is None:
            merged.append(cand)
    return merged, conflicts


def segment_bands_and_columns(regions: list[Region]) -> list[Region]:
    """Segment horizontal bands at spanning headings/graphics (>70% width), then sort columns via whitespace gutters."""
    if not regions:
        return []
    boxes = [(r, r.polygon.bbox()) for r in regions]
    text_area_x0 = min(b.x0 for _, b in boxes)
    text_area_x1 = max(b.x1 for _, b in boxes)
    text_area_w = max(0.01, text_area_x1 - text_area_x0)

    def _is_spanning(r: Region, b: NormalizedBox) -> bool:
        rel_w = (b.x1 - b.x0) / text_area_w
        if rel_w <= _SPANNING_THRESHOLD:
            return False
        return r.kind in {
            RegionKind.TITLE,
            RegionKind.HEADING,
            RegionKind.TABLE,
            RegionKind.FIGURE,
            RegionKind.CHART,
            RegionKind.HEADER,
            RegionKind.FOOTER,
        }

    # Separate top-to-bottom bands split by spanning elements
    sorted_y = sorted(boxes, key=lambda pair: (pair[1].y0, pair[1].x0))
    bands: list[tuple[str, list[tuple[Region, NormalizedBox]]]] = []
    current: list[tuple[Region, NormalizedBox]] = []
    for r, b in sorted_y:
        if _is_spanning(r, b):
            if current:
                bands.append(("flow", current))
                current = []
            bands.append(("spanning", [(r, b)]))
        else:
            current.append((r, b))
    if current:
        bands.append(("flow", current))

    ordered: list[Region] = []
    for kind, items in bands:
        if kind == "spanning" or len(items) <= 1:
            for r, _ in items:
                ordered.append(r)
            continue
        band_y0 = min(b.y0 for _, b in items)
        band_y1 = max(b.y1 for _, b in items)
        band_h = max(0.01, band_y1 - band_y0)

        # Sample 100 vertical bins across [text_area_x0, text_area_x1] to find persistent whitespace gutters.
        bins = 100
        blocked_coverage = [0.0] * bins
        for _, b in items:
            ix0 = max(0, min(bins - 1, int(((b.x0 - text_area_x0) / text_area_w) * bins)))
            ix1 = max(0, min(bins, int(((b.x1 - text_area_x0) / text_area_w) * bins) + 1))
            y_frac = (b.y1 - b.y0) / band_h
            for i in range(ix0, ix1):
                blocked_coverage[i] = min(1.0, blocked_coverage[i] + y_frac)

        # A gutter bin has <= (1 - 0.60) = 0.40 vertical occupancy.
        free = [cov <= (1.0 - _GUTTER_MIN_COVERAGE) for cov in blocked_coverage]
        # Restrict gutter detection to interior between left and right extremes of flow items
        min_x = min(b.x0 for _, b in items)
        max_x = max(b.x1 for _, b in items)
        start_bin = max(1, int(((min_x - text_area_x0) / text_area_w) * bins) + 1)
        end_bin = min(bins - 1, int(((max_x - text_area_x0) / text_area_w) * bins))

        gutters: list[float] = []
        i = start_bin
        while i < end_bin:
            if free[i]:
                j = i
                while j < end_bin and free[j]:
                    j += 1
                width_frac = (j - i) / bins
                if width_frac >= _GUTTER_MIN_WIDTH:
                    # Only treat as gutter if items exist on both sides
                    gx = text_area_x0 + ((i + j) / 2.0 / bins) * text_area_w
                    has_left = any(b.x1 <= gx + 0.01 for _, b in items)
                    has_right = any(b.x0 >= gx - 0.01 for _, b in items)
                    if has_left and has_right:
                        gutters.append(gx)
                i = j
            else:
                i += 1

        if not gutters:
            ordered.extend(r for r, _ in sorted(items, key=lambda p: (round(p[1].y0, 3), p[1].x0)))
        else:
            col_buckets: list[list[tuple[Region, NormalizedBox]]] = [[] for _ in range(len(gutters) + 1)]
            for r, b in items:
                cx = (b.x0 + b.x1) / 2.0
                col = 0
                for g in gutters:
                    if cx > g:
                        col += 1
                col_buckets[col].append((r, b))
            for col_items in col_buckets:
                ordered.extend(r for r, _ in sorted(col_items, key=lambda p: (p[1].y0, p[1].x0)))

    return [r.model_copy(update={"order_index": idx}) for idx, r in enumerate(ordered)]


@dataclass
class LayoutResult:
    regions: list[Region]
    edges: list[Edge] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)


def build_layout(primary: list[Region], secondary: list[Region] | None = None) -> LayoutResult:
    merged, conflicts = merge_proposals(primary, secondary or [])
    ordered = segment_bands_and_columns(merged)
    edges: list[Edge] = []
    # Link reading-order follows edges between consecutive prose blocks ending mid-sentence.
    for prev, curr in zip(ordered, ordered[1:]):
        if prev.kind in {RegionKind.PARAGRAPH, RegionKind.LIST_ITEM} and curr.kind == RegionKind.PARAGRAPH:
            text = prev.raw_text.rstrip()
            if (
                text
                and text[-1] not in ".!?:;\"')]"
                and not prev.is_repeated_furniture
                and not curr.is_repeated_furniture
            ):
                edges.append(
                    Edge(
                        from_kind="region",
                        from_id=prev.id,
                        relation=EdgeRelation.FOLLOWS,
                        to_kind="region",
                        to_id=curr.id,
                    )
                )
    return LayoutResult(regions=ordered, edges=edges, conflicts=conflicts)
