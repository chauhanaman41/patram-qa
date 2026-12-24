"""Unified snapshot-prefiltered hybrid search index orchestrating BM25, dense, exact ID, RRF, and rerank."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from patram_qa.contracts.evidence import Chunk

from .dense import BGEM3Embedder, DenseIndex, LexicalHashDenseEncoder
from .expand import EvidenceGroup, expand_evidence_groups, pack_groups_within_budget
from .fusion import FusedCandidate, reciprocal_rank_fusion
from .lexical import BM25Index, exact_identifier_search
from .rerank import BGEReranker, FeatureCrossReranker, RerankedCandidate


@dataclass
class SearchHit:
    fused_candidates: list[FusedCandidate]
    reranked: list[RerankedCandidate]
    groups: list[EvidenceGroup]
    packed_batches: list[list[EvidenceGroup]]
    exact_reserved_ids: list[str] = field(default_factory=list)
    channels_used: list[str] = field(default_factory=list)


class HybridSearchIndex:
    """Filters workspace/snapshot/version BEFORE lexical or vector retrieval."""

    def __init__(
        self, chunks: list[Chunk], *, k1: float = 1.2, b: float = 0.75, neural: bool = False
    ) -> None:
        self._chunks = list(chunks)
        self._by_id = {str(c.id): c for c in chunks}
        self._reranker = BGEReranker() if neural else FeatureCrossReranker()
        self._encoder = BGEM3Embedder() if neural else LexicalHashDenseEncoder()
        self._k1, self._b = k1, b

    def _prefilter(
        self,
        *,
        snapshot_id: UUID | str | None = None,
        allowed_version_ids: set[str] | None = None,
    ) -> list[Chunk]:
        out: list[Chunk] = []
        for ch in self._chunks:
            if snapshot_id is not None and str(ch.snapshot_id) != str(snapshot_id):
                continue
            if allowed_version_ids is not None and str(ch.version_id) not in allowed_version_ids:
                continue
            out.append(ch)
        return out

    def query(
        self,
        variants: list[str],
        *,
        snapshot_id: UUID | str | None = None,
        allowed_version_ids: set[str] | None = None,
        exact_codes: list[str] | None = None,
        fiscal_period: str | None = None,
        hits_per_channel: int = 60,
        rrf_k: int = 60,
        rerank_top_k: int = 40,
        expand_top_k: int = 12,
        enable_page_support_bonus: bool = False,
        enable_page_diversity: bool = True,
        disable_dense: bool = False,
        disable_lexical: bool = False,
    ) -> SearchHit:
        scoped = self._prefilter(snapshot_id=snapshot_id, allowed_version_ids=allowed_version_ids)
        ranked_lists: dict[str, list[Chunk]] = {}
        bm25 = BM25Index(scoped, k1=self._k1, b=self._b) if (scoped and not disable_lexical) else None
        dense = DenseIndex(scoped, self._encoder) if (scoped and not disable_dense) else None

        reserved_ids: set[str] = set()
        if exact_codes:
            exact_hits = exact_identifier_search(scoped, exact_codes, fiscal_period=fiscal_period)
            if exact_hits:
                ranked_lists["exact_codes"] = exact_hits
                reserved_ids.update(str(c.id) for c in exact_hits)

        seen_variants: list[str] = []
        for v in variants:
            nv = v.strip()
            if not nv or nv in seen_variants:
                continue
            if len(seen_variants) >= 3:
                break
            seen_variants.append(nv)
            if bm25 is not None:
                lex_hits = [c for c, _ in bm25.search(nv, top_k=hits_per_channel)]
                if lex_hits:
                    ranked_lists[f"bm25:{len(seen_variants)}"] = lex_hits
            if dense is not None:
                d_hits = [c for c, _ in dense.search(nv, top_k=hits_per_channel)]
                if d_hits:
                    ranked_lists[f"dense:{len(seen_variants)}"] = d_hits

        fused = reciprocal_rank_fusion(ranked_lists, k=rrf_k, top_n=max(rerank_top_k * 2, 80))
        # Ensure exact reserved hits remain present even if dense suppressed or variant differed
        fused_ids = {str(fc.chunk.id) for fc in fused}
        for rid in sorted(reserved_ids):
            if rid not in fused_ids and rid in self._by_id:
                fused.append(
                    FusedCandidate(
                        chunk=self._by_id[rid],
                        rrf_score=0.0,
                        raw_ranks={"exact_codes": 1},
                        channels=["exact_codes"],
                    )
                )

        rerank_query = " ".join(seen_variants)
        reranked = self._reranker.rerank(
            rerank_query,
            fused,
            top_k=rerank_top_k,
            reserved_chunk_ids=reserved_ids,
            enable_page_support_bonus=enable_page_support_bonus,
            enable_page_diversity=enable_page_diversity,
        )
        groups = expand_evidence_groups(reranked, self._by_id, expand_top_k=expand_top_k)
        packed = pack_groups_within_budget(groups)
        return SearchHit(
            fused_candidates=fused,
            reranked=reranked,
            groups=groups,
            packed_batches=packed,
            exact_reserved_ids=sorted(reserved_ids),
            channels_used=sorted(ranked_lists.keys()),
        )
