"""Reciprocal Rank Fusion (k=60, 1-indexed ranks, duplicate normalization, deterministic chunk ID tie-break)."""

from __future__ import annotations

from dataclasses import dataclass, field

from patram_qa.contracts.evidence import Chunk


@dataclass
class FusedCandidate:
    chunk: Chunk
    rrf_score: float
    raw_ranks: dict[str, int] = field(default_factory=dict)
    channels: list[str] = field(default_factory=list)


def reciprocal_rank_fusion(
    ranked_lists: dict[str, list[Chunk]],
    *,
    k: int = 60,
    top_n: int = 120,
) -> list[FusedCandidate]:
    """Sum 1/(k + rank) over distinct channel lists (rank starts at 1); dedupe within each list."""
    by_id: dict[str, FusedCandidate] = {}
    for list_name, chunks in ranked_lists.items():
        seen_in_list: set[str] = set()
        rank = 0
        for ch in chunks:
            cid = str(ch.id)
            if cid in seen_in_list:
                continue
            seen_in_list.add(cid)
            rank += 1
            inc = 1.0 / (k + rank)
            if cid not in by_id:
                by_id[cid] = FusedCandidate(
                    chunk=ch, rrf_score=inc, raw_ranks={list_name: rank}, channels=[list_name]
                )
            else:
                by_id[cid].rrf_score += inc
                by_id[cid].raw_ranks[list_name] = rank
                by_id[cid].channels.append(list_name)

    fused = list(by_id.values())
    fused.sort(key=lambda c: (-c.rrf_score, str(c.chunk.id)))
    return fused[:top_n]
