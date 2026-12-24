"""Evidence group expansion and 28,672-token budget packing without clipping."""

from __future__ import annotations

from dataclasses import dataclass, field

from patram_qa.contracts.evidence import Chunk

from .rerank import RerankedCandidate


@dataclass
class EvidenceGroup:
    group_id: str
    primary_chunks: list[Chunk]
    dependency_chunks: list[Chunk] = field(default_factory=list)
    total_tokens: int = 0
    page_indices: list[int] = field(default_factory=list)
    has_contradiction: bool = False


def expand_evidence_groups(
    reranked: list[RerankedCandidate],
    all_chunks_by_id: dict[str, Chunk],
    *,
    expand_top_k: int = 12,
) -> list[EvidenceGroup]:
    """Expand top children into unique evidence groups adding parents and mandatory dependency links."""
    groups: list[EvidenceGroup] = []
    seen_groups: set[str] = set()
    for cand in reranked[:expand_top_k]:
        ch = cand.fused.chunk
        parent_key = str(ch.parent_id or ch.id)
        if parent_key in seen_groups:
            # Attach additional primary child to existing group without duplicating dependencies
            for g in groups:
                if g.group_id == parent_key and ch not in g.primary_chunks:
                    g.primary_chunks.append(ch)
                    g.total_tokens += ch.token_count
                    if ch.page_index not in g.page_indices:
                        g.page_indices.append(ch.page_index)
            continue
        seen_groups.add(parent_key)

        deps: list[Chunk] = []
        seen_dep_ids: set[str] = {str(ch.id)}
        if ch.parent_id and str(ch.parent_id) in all_chunks_by_id:
            p = all_chunks_by_id[str(ch.parent_id)]
            deps.append(p)
            seen_dep_ids.add(str(p.id))
        for dep_id in ch.dependency_chunk_ids:
            did = str(dep_id)
            if did not in seen_dep_ids and did in all_chunks_by_id:
                deps.append(all_chunks_by_id[did])
                seen_dep_ids.add(did)

        tot = ch.token_count + sum(d.token_count for d in deps)
        groups.append(
            EvidenceGroup(
                group_id=parent_key,
                primary_chunks=[ch],
                dependency_chunks=deps,
                total_tokens=tot,
                page_indices=[ch.page_index],
            )
        )
    return groups


def pack_groups_within_budget(
    groups: list[EvidenceGroup],
    *,
    input_token_cap: int = 28672,
    wrapper_overhead: int = 512,
) -> list[list[EvidenceGroup]]:
    """Partition evidence groups into complete batches never exceeding input_token_cap (C06)."""
    usable = max(1, input_token_cap - wrapper_overhead)
    batches: list[list[EvidenceGroup]] = []
    cur: list[EvidenceGroup] = []
    cur_tokens = 0
    for g in groups:
        if g.total_tokens > usable:
            # Oversized group gets its own dedicated batch for tiled verification; never clip context silently.
            if cur:
                batches.append(cur)
                cur, cur_tokens = [], 0
            batches.append([g])
            continue
        if cur and cur_tokens + g.total_tokens > usable:
            batches.append(cur)
            cur, cur_tokens = [g], g.total_tokens
        else:
            cur.append(g)
            cur_tokens += g.total_tokens
    if cur:
        batches.append(cur)
    return batches
