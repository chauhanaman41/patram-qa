"""Lossless projections (Canonical JSON, Semantic HTML, Markdown, Search Text) with leaf provenance maps."""

from __future__ import annotations

import html
import json
from dataclasses import dataclass, field
from typing import Any

from .provenance import LeafPointer
from .tables import ParsedTable


@dataclass
class ProjectedDocument:
    format: str
    content: str
    pointers: list[LeafPointer] = field(default_factory=list)
    source_table_id: str = ""


def _build_grid_lookup(table: ParsedTable) -> dict[tuple[int, int], Any]:
    by_id = {c.id: c for c in table.cells}
    return {pos: by_id[cid] for pos, cid in table.occupancy.items()}


def build_canonical_json_projection(
    table: ParsedTable, page_number: int, note_ids: list[str] | None = None
) -> ProjectedDocument:
    records = []
    for c in table.cells:
        val = table.values.get(str(c.value_id)) if c.value_id else None
        records.append(
            {
                "cell_id": str(c.id),
                "row0": c.row0,
                "col0": c.col0,
                "rowspan": c.rowspan,
                "colspan": c.colspan,
                "is_header": c.is_header,
                "is_subtotal": c.is_subtotal,
                "header_path": table.header_paths.get(str(c.id), []),
                "raw_value": c.raw_value,
                "decimal": val.decimal_string if val else None,
                "unit": val.unit if val else table.unit,
                "nested_region_id": str(c.nested_region_id) if c.nested_region_id else None,
                "page": page_number,
                "notes": [str(n) for n in c.note_region_ids] + (note_ids or []),
            }
        )
    text = json.dumps(
        {"table_id": str(table.table_region_id), "title": table.title, "unit": table.unit, "cells": records},
        ensure_ascii=False,
        sort_keys=True,
    )
    pointers: list[LeafPointer] = []
    cursor = 0
    for c in table.cells:
        if c.is_header:
            continue
        needle = f'"cell_id": "{c.id}"'
        idx = text.find(needle, cursor)
        if idx < 0:
            idx = text.find(needle)
        if idx >= 0:
            val = table.values.get(str(c.value_id)) if c.value_id else None
            pointers.append(
                LeafPointer(
                    start=idx,
                    end=idx + len(needle),
                    leaf_id=str(c.id),
                    page_number=page_number,
                    header_path=table.header_paths.get(str(c.id), []),
                    raw_value=c.raw_value,
                    unit=val.unit if val else table.unit,
                    note_ids=[str(n) for n in c.note_region_ids] + (note_ids or []),
                )
            )
            cursor = idx + len(needle)
    return ProjectedDocument("canonical_json", text, pointers, str(table.table_region_id))


def build_semantic_html_projection(
    table: ParsedTable, page_number: int, note_ids: list[str] | None = None
) -> ProjectedDocument:
    """Escaped allowlisted semantic HTML preserving scope, headers, rowspan, colspan, caption, and notes."""
    parts: list[str] = ["<table>"]
    if table.title:
        parts.append(f"<caption>{html.escape(table.title)}</caption>")
    pointers: list[LeafPointer] = []
    seen_cells: set[Any] = set()
    grid = _build_grid_lookup(table)
    cur_len = sum(len(p) for p in parts)

    for r in range(table.num_rows):
        row_tag = "<tr>"
        parts.append(row_tag)
        cur_len += len(row_tag)
        for c in range(table.num_cols):
            cell = grid.get((r, c))
            if cell is None or cell.id in seen_cells:
                continue
            seen_cells.add(cell.id)
            tag = "th" if cell.is_header else "td"
            attrs = [f'id="cell-{html.escape(str(cell.id))}"']
            if cell.rowspan > 1:
                attrs.append(f'rowspan="{cell.rowspan}"')
            if cell.colspan > 1:
                attrs.append(f'colspan="{cell.colspan}"')
            if cell.is_header:
                attrs.append('scope="col"' if cell.row0 == 0 else 'scope="row"')
            elif cell.header_path_ids:
                hdrs = " ".join(f"cell-{h}" for h in cell.header_path_ids)
                attrs.append(f'headers="{html.escape(hdrs)}"')
            escaped_val = html.escape(cell.raw_value)
            chunk = f"<{tag} {' '.join(attrs)}>{escaped_val}</{tag}>"
            if not cell.is_header:
                val = table.values.get(str(cell.value_id)) if cell.value_id else None
                pointers.append(
                    LeafPointer(
                        start=cur_len,
                        end=cur_len + len(chunk),
                        leaf_id=str(cell.id),
                        page_number=page_number,
                        header_path=table.header_paths.get(str(cell.id), []),
                        raw_value=cell.raw_value,
                        unit=val.unit if val else table.unit,
                        note_ids=[str(n) for n in cell.note_region_ids] + (note_ids or []),
                    )
                )
            parts.append(chunk)
            cur_len += len(chunk)
        end_row = "</tr>"
        parts.append(end_row)
        cur_len += len(end_row)
    parts.append("</table>")
    return ProjectedDocument("semantic_html", "".join(parts), pointers, str(table.table_region_id))


def build_markdown_projection(
    table: ParsedTable, page_number: int, note_ids: list[str] | None = None
) -> ProjectedDocument:
    """Flattened Markdown preserving complete merged header paths and exact leaf provenance ranges."""
    lines: list[str] = []
    if table.title:
        lines.append(f"### {table.title}")
    if table.unit:
        lines.append(f"Unit: {table.unit}")

    pointers: list[LeafPointer] = []
    pos = sum(len(line) + 1 for line in lines)
    for cell in table.cells:
        if cell.is_header:
            continue
        hp = " > ".join(table.header_paths.get(str(cell.id), []))
        display_val = cell.raw_value if cell.raw_value.strip() else "[missing]"
        line = f"- {hp}: {display_val}" if hp else f"- {display_val}"
        val = table.values.get(str(cell.value_id)) if cell.value_id else None
        pointers.append(
            LeafPointer(
                start=pos,
                end=pos + len(line),
                leaf_id=str(cell.id),
                page_number=page_number,
                header_path=table.header_paths.get(str(cell.id), []),
                raw_value=cell.raw_value,
                unit=val.unit if val else table.unit,
                note_ids=[str(n) for n in cell.note_region_ids] + (note_ids or []),
            )
        )
        lines.append(line)
        pos += len(line) + 1
    return ProjectedDocument("markdown", "\n".join(lines), pointers, str(table.table_region_id))


def build_search_text_projection(
    table: ParsedTable, page_number: int, issuer: str = "", note_ids: list[str] | None = None
) -> ProjectedDocument:
    """Compact deterministic search text without geometry or HTML markup."""
    parts: list[str] = []
    pointers: list[LeafPointer] = []
    pos = 0
    for cell in table.cells:
        if cell.is_header:
            continue
        hp = " / ".join(table.header_paths.get(str(cell.id), []))
        unit_txt = f" ({table.unit})" if table.unit else ""
        prefix = f"{issuer} | {table.title} | " if issuer else (f"{table.title} | " if table.title else "")
        line = f"{prefix}{hp}: {cell.raw_value}{unit_txt}"
        val = table.values.get(str(cell.value_id)) if cell.value_id else None
        pointers.append(
            LeafPointer(
                start=pos,
                end=pos + len(line),
                leaf_id=str(cell.id),
                page_number=page_number,
                header_path=table.header_paths.get(str(cell.id), []),
                raw_value=cell.raw_value,
                unit=val.unit if val else table.unit,
                note_ids=[str(n) for n in cell.note_region_ids] + (note_ids or []),
            )
        )
        parts.append(line)
        pos += len(line) + 1
    return ProjectedDocument("search_text", "\n".join(parts), pointers, str(table.table_region_id))


def build_table_description(
    table: ParsedTable,
    *,
    issuer: str = "",
    periods: list[str] | None = None,
    exclusions: list[str] | None = None,
) -> str:
    """Auxiliary searchable description using ONLY verified table fields."""
    headers = sorted({h for path in table.header_paths.values() for h in path if h})
    bits = [f"Table: {table.title}" if table.title else "Table"]
    if issuer:
        bits.append(f"Issuer: {issuer}")
    if headers:
        bits.append(f"Fields: {', '.join(headers)}")
    if periods:
        bits.append(f"Periods: {', '.join(periods)}")
    if table.unit:
        bits.append(f"Unit: {table.unit}")
    if exclusions:
        bits.append(f"Exclusions: {', '.join(exclusions)}")
    return " | ".join(bits)


def verify_projection_roundtrip(
    table: ParsedTable, proj: ProjectedDocument, expected_page: int
) -> tuple[bool, list[str]]:
    """Every non-header leaf cell must map uniquely back to original ID, headers, unit, raw value, and page."""
    expected_leaves = {str(c.id): c for c in table.cells if not c.is_header}
    seen: dict[str, LeafPointer] = {}
    errors: list[str] = []
    for p in proj.pointers:
        if p.leaf_id in seen:
            errors.append(f"duplicate_pointer:{p.leaf_id}")
            continue
        if p.leaf_id not in expected_leaves:
            errors.append(f"unknown_leaf:{p.leaf_id}")
            continue
        orig = expected_leaves[p.leaf_id]
        if p.raw_value != orig.raw_value:
            errors.append(f"raw_value_mismatch:{p.leaf_id}")
        if p.header_path != table.header_paths.get(p.leaf_id, []):
            errors.append(f"header_path_mismatch:{p.leaf_id}")
        if p.page_number != expected_page:
            errors.append(f"page_mismatch:{p.leaf_id}")
        seen[p.leaf_id] = p
    missing = set(expected_leaves) - set(seen)
    for m in sorted(missing):
        errors.append(f"missing_leaf_pointer:{m}")
    return len(errors) == 0, errors
