"""Structural chunking (180-320 child tokens, 900-1500 parent tokens) + fixed 256/32 ablation baseline."""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

from patram_qa.contracts.evidence import Chunk
from patram_qa.evidence.tables import ParsedTable
from patram_qa.language.protect import extract_exact_codes

_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def estimate_tokens(text: str) -> int:
    return max(0, len(text.split()))


@dataclass(frozen=True)
class ChunkingConfig:
    child_min_tokens: int = 180
    child_max_tokens: int = 320
    parent_min_tokens: int = 900
    parent_max_tokens: int = 1500
    fixed_window_tokens: int = 256
    fixed_overlap_tokens: int = 32


def chunk_prose(
    text: str,
    *,
    snapshot_id: UUID,
    version_id: UUID,
    page_index: int,
    parent_id: UUID,
    region_ids: list[UUID],
    title: str = "",
    header_path: str = "",
    cfg: ChunkingConfig | None = None,
    dependency_chunk_ids: list[UUID] | None = None,
) -> list[Chunk]:
    """Split prose on sentence boundaries (clause fallback), keeping oversized single clauses non-standalone with locators."""
    c = cfg or ChunkingConfig()
    sents = [s.strip() for s in _SENT_SPLIT_RE.split(text.strip()) if s.strip()]
    if not sents:
        return []

    chunks: list[Chunk] = []
    cur: list[str] = []
    cur_toks = 0
    for sent in sents:
        stoks = estimate_tokens(sent)
        if stoks > c.child_max_tokens:
            if cur:
                joined = " ".join(cur)
                chunks.append(
                    Chunk(
                        snapshot_id=snapshot_id,
                        version_id=version_id,
                        page_index=page_index,
                        parent_id=parent_id,
                        region_ids=region_ids,
                        dependency_chunk_ids=dependency_chunk_ids or [],
                        kind="paragraph",
                        title=title,
                        header_path=header_path,
                        exact_codes=extract_exact_codes(joined),
                        search_text=joined,
                        raw_text=joined,
                        token_count=cur_toks,
                        is_standalone=True,
                    )
                )
                cur, cur_toks = [], 0
            # Retain intact oversized source and emit non-standalone shorter locator passages (C05).
            words = sent.split()
            for start in range(0, len(words), max(1, c.child_max_tokens - 16)):
                piece = " ".join(words[start : start + c.child_max_tokens])
                chunks.append(
                    Chunk(
                        snapshot_id=snapshot_id,
                        version_id=version_id,
                        page_index=page_index,
                        parent_id=parent_id,
                        region_ids=region_ids,
                        dependency_chunk_ids=dependency_chunk_ids or [],
                        kind="paragraph_locator",
                        title=title,
                        header_path=header_path,
                        exact_codes=extract_exact_codes(piece),
                        search_text=piece,
                        raw_text=sent,
                        token_count=estimate_tokens(piece),
                        is_standalone=False,
                        metadata={"full_source_retained": True, "offset_words": start},
                    )
                )
            continue

        if cur and cur_toks + stoks > c.child_max_tokens:
            joined = " ".join(cur)
            chunks.append(
                Chunk(
                    snapshot_id=snapshot_id,
                    version_id=version_id,
                    page_index=page_index,
                    parent_id=parent_id,
                    region_ids=region_ids,
                    dependency_chunk_ids=dependency_chunk_ids or [],
                    kind="paragraph",
                    title=title,
                    header_path=header_path,
                    exact_codes=extract_exact_codes(joined),
                    search_text=joined,
                    raw_text=joined,
                    token_count=cur_toks,
                    is_standalone=True,
                )
            )
            # One-sentence overlap only on forced split
            cur = [cur[-1], sent]
            cur_toks = estimate_tokens(cur[0]) + stoks
        else:
            cur.append(sent)
            cur_toks += stoks

    if cur:
        joined = " ".join(cur)
        chunks.append(
            Chunk(
                snapshot_id=snapshot_id,
                version_id=version_id,
                page_index=page_index,
                parent_id=parent_id,
                region_ids=region_ids,
                dependency_chunk_ids=dependency_chunk_ids or [],
                kind="paragraph",
                title=title,
                header_path=header_path,
                exact_codes=extract_exact_codes(joined),
                search_text=joined,
                raw_text=joined,
                token_count=estimate_tokens(joined),
                is_standalone=True,
            )
        )
    return chunks


def chunk_table_rows(
    table: ParsedTable,
    *,
    snapshot_id: UUID,
    version_id: UUID,
    page_index: int,
    parent_id: UUID,
    issuer: str = "",
    exclusions: list[str] | None = None,
    cfg: ChunkingConfig | None = None,
) -> list[Chunk]:
    """Emit complete row-group chunks with repeated header paths (never truncate a cell or number)."""
    c = cfg or ChunkingConfig()
    rows: dict[int, list[str]] = {}
    row_codes: dict[int, list[str]] = {}
    row_subtotal: dict[int, bool] = {}
    for cell in table.cells:
        if cell.is_header:
            continue
        hp = " / ".join(table.header_paths.get(str(cell.id), []))
        unit_txt = f" [{table.unit}]" if table.unit else ""
        fact = f"{hp}: {cell.raw_value}{unit_txt}" if hp else f"{cell.raw_value}{unit_txt}"
        rows.setdefault(cell.row0, []).append(fact)
        row_codes.setdefault(cell.row0, []).extend(extract_exact_codes(cell.raw_value))
        row_subtotal[cell.row0] = row_subtotal.get(cell.row0, False) or cell.is_subtotal

    chunks: list[Chunk] = []
    cur_lines: list[str] = []
    cur_codes: list[str] = []
    cur_toks = 0
    prefix = f"{issuer} | {table.title}" if issuer else table.title
    excl_txt = f" | Exclusions: {', '.join(exclusions)}" if exclusions else ""

    for r_idx in sorted(rows):
        line = " ; ".join(rows[r_idx])
        ltoks = estimate_tokens(line)
        if cur_lines and cur_toks + ltoks > c.child_max_tokens:
            body = f"{prefix}{excl_txt}\n" + "\n".join(cur_lines)
            chunks.append(
                Chunk(
                    snapshot_id=snapshot_id,
                    version_id=version_id,
                    page_index=page_index,
                    parent_id=parent_id,
                    region_ids=[table.table_region_id],
                    kind="table_rows",
                    title=table.title,
                    header_path=prefix,
                    exact_codes=sorted(set(cur_codes)),
                    unit=table.unit,
                    search_text=body,
                    raw_text=body,
                    token_count=estimate_tokens(body),
                    is_standalone=True,
                )
            )
            cur_lines, cur_codes, cur_toks = [], [], 0
        # Never cut inside a row; oversized single row gets its own chunk (non-standalone if exceeding max)
        cur_lines.append(line)
        cur_codes.extend(row_codes.get(r_idx, []))
        cur_toks += ltoks
        if ltoks > c.child_max_tokens:
            body = f"{prefix}{excl_txt}\n{line}"
            chunks.append(
                Chunk(
                    snapshot_id=snapshot_id,
                    version_id=version_id,
                    page_index=page_index,
                    parent_id=parent_id,
                    region_ids=[table.table_region_id],
                    kind="table_rows",
                    title=table.title,
                    header_path=prefix,
                    exact_codes=sorted(set(cur_codes)),
                    unit=table.unit,
                    search_text=body,
                    raw_text=body,
                    token_count=estimate_tokens(body),
                    is_standalone=False,
                    metadata={"oversized_row": True, "is_subtotal": row_subtotal.get(r_idx, False)},
                )
            )
            cur_lines, cur_codes, cur_toks = [], [], 0

    if cur_lines:
        body = f"{prefix}{excl_txt}\n" + "\n".join(cur_lines)
        chunks.append(
            Chunk(
                snapshot_id=snapshot_id,
                version_id=version_id,
                page_index=page_index,
                parent_id=parent_id,
                region_ids=[table.table_region_id],
                kind="table_rows",
                title=table.title,
                header_path=prefix,
                exact_codes=sorted(set(cur_codes)),
                unit=table.unit,
                search_text=body,
                raw_text=body,
                token_count=estimate_tokens(body),
                is_standalone=True,
            )
        )
    return chunks


def chunk_chart(
    chart_region_id: UUID,
    title: str,
    series_name: str,
    points_summary: list[str],
    *,
    snapshot_id: UUID,
    version_id: UUID,
    page_index: int,
    parent_id: UUID,
    unit: str | None = None,
    axis_side: str = "left",
) -> Chunk:
    """One chart child per series with bound axis and verified point facts."""
    body = (
        f"Chart: {title} | Series: {series_name} | Axis: {axis_side}"
        + (f" ({unit})" if unit else "")
        + "\n"
        + " ; ".join(points_summary)
    )
    return Chunk(
        snapshot_id=snapshot_id,
        version_id=version_id,
        page_index=page_index,
        parent_id=parent_id,
        region_ids=[chart_region_id],
        kind="chart_series",
        title=title,
        header_path=f"{title} / {series_name}",
        unit=unit,
        search_text=body,
        raw_text=body,
        token_count=estimate_tokens(body),
        is_standalone=True,
    )


def chunk_fixed_window(
    text: str,
    *,
    snapshot_id: UUID,
    version_id: UUID,
    page_index: int,
    region_ids: list[UUID],
    window: int = 256,
    overlap: int = 32,
) -> list[Chunk]:
    """Fixed 256/32 token window baseline strictly for guide 09 ablation C."""
    words = text.split()
    if not words:
        return []
    step = max(1, window - overlap)
    out: list[Chunk] = []
    for start in range(0, len(words), step):
        seg = " ".join(words[start : start + window])
        out.append(
            Chunk(
                snapshot_id=snapshot_id,
                version_id=version_id,
                page_index=page_index,
                region_ids=region_ids,
                kind="fixed_window",
                exact_codes=extract_exact_codes(seg),
                search_text=seg,
                raw_text=seg,
                token_count=estimate_tokens(seg),
                is_standalone=False,
            )
        )
        if start + window >= len(words):
            break
    return out
