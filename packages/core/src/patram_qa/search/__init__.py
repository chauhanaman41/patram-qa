"""Hybrid lexical + dense + exact-identifier search, RRF fusion, reranking, expansion, and coverage."""

from __future__ import annotations

from .chunk import (
    ChunkingConfig,
    chunk_chart,
    chunk_fixed_window,
    chunk_prose,
    chunk_table_rows,
)
from .coverage import CoverageReport, check_corpus_coverage
from .dense import BGEM3Embedder, DenseIndex, LexicalHashDenseEncoder
from .expand import EvidenceGroup, expand_evidence_groups, pack_groups_within_budget
from .fusion import FusedCandidate, reciprocal_rank_fusion
from .index import HybridSearchIndex, SearchHit
from .lexical import BM25Index, exact_identifier_search
from .rerank import BGEReranker, FeatureCrossReranker, RerankedCandidate

__all__ = [
    "BGEM3Embedder",
    "BGEReranker",
    "BM25Index",
    "ChunkingConfig",
    "CoverageReport",
    "DenseIndex",
    "EvidenceGroup",
    "FeatureCrossReranker",
    "FusedCandidate",
    "HybridSearchIndex",
    "LexicalHashDenseEncoder",
    "RerankedCandidate",
    "SearchHit",
    "check_corpus_coverage",
    "chunk_chart",
    "chunk_fixed_window",
    "chunk_prose",
    "chunk_table_rows",
    "exact_identifier_search",
    "expand_evidence_groups",
    "pack_groups_within_budget",
    "reciprocal_rank_fusion",
]
