# Decision 0001: Local SQLite/FTS5/Filesystem Storage Profile Alongside Production Adapters

- **Date:** 2026-12-24
- **Status:** Historical design, superseded by [0004](0004-local-evidence.md). The deployment statements below describe the original target. See the build log for verified behavior.
- **Triggering evidence:** Development host runs Windows 11 without Docker, PostgreSQL 16, Redis, OpenSearch, or MinIO installed. Free space on `C:` is ~7.3 GiB while `D:` has ~116 GiB free.
- **Affected interfaces:** `patram_qa.storage` repository layer, `configs/local.yaml`, `patram-qa doctor`.
- **Decision:** Keep full PostgreSQL 16 (SQLAlchemy 2 + Alembic), OpenSearch 2 k-NN index templates, S3/MinIO object client, Redis/Celery worker queues, and `compose.yaml` implemented and ready for Docker/Linux deployments. Add a `local` profile backed by SQLite (WAL mode, strict foreign keys, transaction outbox, idempotency table, snapshot pinning), BM25/FTS5-compatible lexical + vector cosine index, and immutable SHA-256 filesystem object store under `var/objects/`.
- **Comparison:** Requiring Docker blocks all local development and automated verification on this host; replacing Postgres/OpenSearch outright violates guide 02. Dual adapters behind one strict `StorageBackend` protocol preserve production parity while enabling real end-to-end execution locally.
- **Tests:** Contract and integration suites run identically against the `local` backend, covering idempotent replay, outbox events, snapshot pinning, atomic index swap, retirement/tombstoning, and concurrent reads during reindex.
- **Migration & rollback:** Switching `PATRAM_PROFILE=production` with `DATABASE_URL`, `REDIS_URL`, `SEARCH_URL`, and `S3_ENDPOINT` activates PostgreSQL/OpenSearch/MinIO/Celery without changing API, worker, or domain service code.
