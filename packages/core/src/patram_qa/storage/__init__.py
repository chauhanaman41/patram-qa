"""Storage backends: immutable object store, local SQLite/FTS, Postgres/OpenSearch/MinIO specs, snapshots, cache."""

from .cache import ContentCache
from .objects import LocalObjectStore, S3ObjectStoreConfig
from .opensearch import build_opensearch_chunk_doc, opensearch_index_template_path
from .postgres import POSTGRES_SCHEMA_SQL, PostgresConfig
from .snapshots import verify_snapshot_counts
from .sqlite_local import LocalRepository

__all__ = [
    "ContentCache",
    "LocalObjectStore",
    "LocalRepository",
    "POSTGRES_SCHEMA_SQL",
    "PostgresConfig",
    "S3ObjectStoreConfig",
    "build_opensearch_chunk_doc",
    "opensearch_index_template_path",
    "verify_snapshot_counts",
]
