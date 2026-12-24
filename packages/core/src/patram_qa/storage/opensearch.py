"""OpenSearch 2 k-NN index document builder matching db/index-templates/opensearch_chunks.json."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from patram_qa.contracts.evidence import Chunk


def opensearch_index_template_path() -> Path:
    return Path("db/index-templates/opensearch_chunks.json")


def build_opensearch_chunk_doc(
    chunk: Chunk,
    *,
    workspace_id: str,
    collection_id: str,
    embedding: list[float] | None = None,
) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "chunk_id": str(chunk.id),
        "workspace_id": workspace_id,
        "collection_id": collection_id,
        "snapshot_id": str(chunk.snapshot_id),
        "version_id": str(chunk.version_id),
        "page_index": chunk.page_index,
        "record_kind": chunk.kind,
        "language": chunk.language,
        "raw_identifiers": chunk.exact_codes,
        "exact_codes": chunk.exact_codes,
        "title": chunk.title,
        "header_path": chunk.header_path,
        "entity_aliases": chunk.entity_aliases,
        "body": chunk.search_text,
        "normalized_metric": chunk.normalized_metric,
        "normalized_entity": chunk.normalized_entity,
        "fiscal_period": chunk.fiscal_period,
        "unit": chunk.unit,
        "parent_id": str(chunk.parent_id) if chunk.parent_id else None,
        "region_ids": [str(r) for r in chunk.region_ids],
        "claim_ids": [str(c) for c in chunk.claim_ids],
        "is_standalone": chunk.is_standalone,
    }
    if embedding is not None:
        doc["embedding"] = embedding
    return doc
