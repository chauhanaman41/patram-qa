"""PostgreSQL 16 schema specification and connection config matching guide 03 relations."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PostgresConfig:
    database_url: str
    pool_size: int = 5


POSTGRES_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS collections (
  id UUID PRIMARY KEY,
  workspace_id UUID NOT NULL,
  name TEXT NOT NULL,
  locale TEXT NOT NULL DEFAULT 'en',
  active_snapshot_id UUID,
  revision INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
  id UUID PRIMARY KEY,
  workspace_id UUID NOT NULL,
  collection_id UUID NOT NULL REFERENCES collections(id),
  index_generation INTEGER NOT NULL,
  model_digest TEXT NOT NULL,
  config_digest TEXT NOT NULL,
  state TEXT NOT NULL,
  coverage JSONB NOT NULL DEFAULT '{}'::jsonb,
  revision INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
  id UUID PRIMARY KEY,
  workspace_id UUID NOT NULL,
  collection_id UUID NOT NULL REFERENCES collections(id),
  title TEXT NOT NULL,
  issuer TEXT NOT NULL DEFAULT '',
  aliases JSONB NOT NULL DEFAULT '[]'::jsonb,
  revision INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS versions (
  id UUID PRIMARY KEY,
  workspace_id UUID NOT NULL,
  collection_id UUID NOT NULL REFERENCES collections(id),
  document_id UUID NOT NULL REFERENCES documents(id),
  source_digest CHAR(64) NOT NULL,
  object_key TEXT NOT NULL,
  filename TEXT NOT NULL,
  revision_label TEXT NOT NULL DEFAULT 'v1',
  supersedes_id UUID REFERENCES versions(id),
  publication_date DATE,
  page_count INTEGER NOT NULL DEFAULT 0,
  rights TEXT NOT NULL DEFAULT 'owner_local',
  status TEXT NOT NULL,
  error_code TEXT,
  failed_pages JSONB NOT NULL DEFAULT '[]'::jsonb,
  revision INTEGER NOT NULL DEFAULT 1,
  retired_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL,
  UNIQUE(document_id, source_digest)
);

CREATE TABLE IF NOT EXISTS snapshot_versions (
  snapshot_id UUID NOT NULL REFERENCES snapshots(id),
  version_id UUID NOT NULL REFERENCES versions(id),
  PRIMARY KEY (snapshot_id, version_id)
);

CREATE TABLE IF NOT EXISTS pages (
  id UUID PRIMARY KEY,
  version_id UUID NOT NULL REFERENCES versions(id),
  pdf_index INTEGER NOT NULL,
  folio TEXT,
  cropbox JSONB NOT NULL,
  mediabox JSONB NOT NULL,
  rotation INTEGER NOT NULL,
  width_pt DOUBLE PRECISION NOT NULL,
  height_pt DOUBLE PRECISION NOT NULL,
  render_sha TEXT NOT NULL,
  transform JSONB NOT NULL,
  status TEXT NOT NULL,
  error_code TEXT,
  UNIQUE(version_id, pdf_index)
);

CREATE TABLE IF NOT EXISTS jobs (
  id UUID PRIMARY KEY,
  workspace_id UUID NOT NULL,
  collection_id UUID,
  idempotency_key TEXT NOT NULL,
  input_digest TEXT NOT NULL,
  stage TEXT NOT NULL,
  state TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  heartbeat TIMESTAMPTZ NOT NULL,
  completed INTEGER NOT NULL DEFAULT 0,
  total INTEGER NOT NULL DEFAULT 0,
  retryable BOOLEAN NOT NULL DEFAULT TRUE,
  error_code TEXT,
  error_message TEXT,
  result_ref TEXT,
  revision INTEGER NOT NULL DEFAULT 1,
  created_at TIMESTAMPTZ NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL,
  UNIQUE(workspace_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS outbox (
  id UUID PRIMARY KEY,
  event_key TEXT NOT NULL UNIQUE,
  event_type TEXT NOT NULL,
  payload JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL,
  sent_at TIMESTAMPTZ
);
"""
