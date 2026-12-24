"""Reading-order helpers: repeated furniture detection, caption/footnote linking, dehyphenation."""

from __future__ import annotations

import re
from collections import defaultdict

from patram_qa.contracts.evidence import Edge, EdgeRelation, Region, RegionKind

from .layout import segment_bands_and_columns

_FIG_NUM_RE = re.compile(r"\b(figure|fig\.?|table|chart|exhibit)\s*([0-9]+(?:\.[0-9]+)*)", re.IGNORECASE)
_SUPERSCRIPT_MAP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_LEGAL_QUALIFIER_RE = re.compile(
    r"\b(exclud\w*|subject to|except|restat\w*|unaudited|note\s+\d+|effective\s+date|in\s+(?:thousands|lakhs|crores|millions)|all\s+figures)\b",
    re.IGNORECASE,
)
_MARKER_RE = re.compile(r"(?:\[(\d+|\*|†|‡)\]|\((\d+|\*|†|‡)\)|([⁰¹²³⁴⁵⁶⁷⁸⁹]+))")
_HYPHEN_BREAK_RE = re.compile(r"([A-Za-z]{2,})-\r?\n([a-z]{2,})")


def reversible_dehyphenate(text: str) -> tuple[str, list[dict[str, object]]]:
    """Join hyphenated line breaks while preserving exact reverse transform edits."""
    edits: list[dict[str, object]] = []

    def _repl(match: re.Match[str]) -> str:
        joined = match.group(1) + match.group(2)
        edits.append(
            {"start": match.start(), "end": match.end(), "original": match.group(0), "joined": joined}
        )
        return joined

    return _HYPHEN_BREAK_RE.sub(_repl, text), edits


def order_blocks(regions: list[Region]) -> list[Region]:
    return segment_bands_and_columns(regions)


def detect_repeated_furniture(pages_regions: dict[int, list[Region]]) -> dict[int, list[Region]]:
    """Suppress repeated headers/footers appearing at similar top/bottom bands on >=60% of >=5 pages, keeping unique qualifiers."""
    page_count = len(pages_regions)
    if page_count < 5:
        return pages_regions

    freq: dict[tuple[str, str, int], set[int]] = defaultdict(set)
    for page_idx, regs in pages_regions.items():
        for r in regs:
            box = r.polygon.bbox()
            band = "top" if box.y1 <= 0.14 else ("bottom" if box.y0 >= 0.86 else "")
            if not band:
                continue
            norm = re.sub(r"\d+", "#", re.sub(r"\s+", " ", r.raw_text.strip().casefold()))
            if not norm:
                continue
            y_bucket = int(round(box.y0 * 20))
            freq[(band, norm, y_bucket)].add(page_idx)

    threshold = 0.60 * page_count
    repeated_keys = {k for k, pages in freq.items() if len(pages) >= threshold}

    updated: dict[int, list[Region]] = {}
    for page_idx, regs in pages_regions.items():
        new_regs: list[Region] = []
        for r in regs:
            box = r.polygon.bbox()
            band = "top" if box.y1 <= 0.14 else ("bottom" if box.y0 >= 0.86 else "")
            norm = re.sub(r"\d+", "#", re.sub(r"\s+", " ", r.raw_text.strip().casefold()))
            y_bucket = int(round(box.y0 * 20))
            has_qualifier = bool(_LEGAL_QUALIFIER_RE.search(r.raw_text))
            is_rep = bool(band and (band, norm, y_bucket) in repeated_keys and not has_qualifier)
            new_regs.append(
                r.model_copy(
                    update={
                        "is_repeated_furniture": is_rep,
                        "is_unique_qualifier": bool(band and has_qualifier and not is_rep),
                    }
                )
            )
        updated[page_idx] = new_regs
    return updated


def link_captions(regions: list[Region]) -> list[Edge]:
    """Link captions to tables/charts/figures by explicit label number before proximity."""
    targets = [r for r in regions if r.kind in {RegionKind.TABLE, RegionKind.CHART, RegionKind.FIGURE}]
    captions = [r for r in regions if r.kind == RegionKind.CAPTION]
    edges: list[Edge] = []
    target_labels: dict[str, list[Region]] = defaultdict(list)
    for t in targets:
        m = _FIG_NUM_RE.search(t.raw_text)
        if m:
            target_labels[f"{m.group(1).lower().rstrip('.')}:{m.group(2)}"].append(t)

    for cap in captions:
        m = _FIG_NUM_RE.search(cap.raw_text)
        matched: Region | None = None
        if m:
            key = f"{m.group(1).lower().rstrip('.')}:{m.group(2)}"
            if target_labels.get(key):
                matched = target_labels[key][0]
        if matched is None and targets:
            cb = cap.polygon.bbox()
            matched = min(
                targets,
                key=lambda t: (
                    abs(t.polygon.bbox().y0 - cb.y1)
                    if t.polygon.bbox().y0 >= cb.y0
                    else abs(cb.y0 - t.polygon.bbox().y1) + 0.05
                ),
            )
        if matched is not None:
            edges.append(
                Edge(
                    from_kind="region",
                    from_id=cap.id,
                    relation=EdgeRelation.QUALIFIES,
                    to_kind="region",
                    to_id=matched.id,
                )
            )
    return edges


def _extract_markers(text: str) -> list[str]:
    out: list[str] = []
    for m in _MARKER_RE.finditer(text):
        raw = m.group(1) or m.group(2) or m.group(3)
        if raw:
            out.append(raw.translate(_SUPERSCRIPT_MAP))
    return out


def link_footnotes(regions: list[Region]) -> tuple[list[Edge], list[str]]:
    """Match superscript/bracketed markers to footnotes on the same page; return unresolved marker IDs."""
    notes_by_marker: dict[str, Region] = {}
    for r in regions:
        if r.kind in {RegionKind.FOOTNOTE, RegionKind.NOTE, RegionKind.FOOTER}:
            if r.is_repeated_furniture:
                continue
            lead = r.raw_text.strip()
            m = re.match(r"^(?:\[?(\d+|\*|†|‡)\]?|[¹²³⁴⁵⁶⁷⁸⁹⁰]+)[\.\)\s:]", lead)
            if m:
                key = (m.group(1) or lead[0]).translate(_SUPERSCRIPT_MAP)
                notes_by_marker[key] = r
            elif lead and lead[0] in "¹²³⁴⁵⁶⁷⁸⁹⁰*†‡":
                notes_by_marker[lead[0].translate(_SUPERSCRIPT_MAP)] = r

    edges: list[Edge] = []
    unresolved: list[str] = []
    for r in regions:
        if r.kind in {RegionKind.FOOTNOTE, RegionKind.NOTE, RegionKind.HEADER, RegionKind.FOOTER}:
            continue
        for marker in _extract_markers(r.raw_text):
            note = notes_by_marker.get(marker)
            if note is not None:
                edges.append(
                    Edge(
                        from_kind="region",
                        from_id=note.id,
                        relation=EdgeRelation.QUALIFIES,
                        to_kind="region",
                        to_id=r.id,
                    )
                )
            else:
                unresolved.append(f"{r.id}:{marker}")
    return edges, unresolved
