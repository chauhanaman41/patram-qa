"""SQLite WAL local repository implementing guide 03 schema, idempotency, outbox, snapshots, and retirement."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

from patram_qa.contracts.answer import Answer
from patram_qa.contracts.common import canonical_digest, new_uuid, utc_now
from patram_qa.contracts.documents import (
    Collection,
    Document,
    Page,
    Snapshot,
    SnapshotState,
    Version,
    VersionStatus,
)
from patram_qa.contracts.errors import ApiError
from patram_qa.contracts.events import Job, JobState, OutboxEvent
from patram_qa.contracts.evidence import Anchor, Cell, Chunk, Claim, Edge, Region, Value
from patram_qa.contracts.views import Dataset, ViewPlan

_SQLITE_DDL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS collections (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, name TEXT NOT NULL, locale TEXT NOT NULL,
  active_snapshot_id TEXT, revision INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, collection_id TEXT NOT NULL REFERENCES collections(id),
  version_ids_json TEXT NOT NULL, index_generation INTEGER NOT NULL, model_digest TEXT NOT NULL,
  config_digest TEXT NOT NULL, state TEXT NOT NULL, coverage_json TEXT NOT NULL,
  revision INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, collection_id TEXT NOT NULL REFERENCES collections(id),
  title TEXT NOT NULL, issuer TEXT NOT NULL, aliases_json TEXT NOT NULL,
  revision INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS versions (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, collection_id TEXT NOT NULL REFERENCES collections(id),
  document_id TEXT NOT NULL REFERENCES documents(id), source_digest TEXT NOT NULL,
  object_key TEXT NOT NULL, filename TEXT NOT NULL, revision_label TEXT NOT NULL,
  supersedes_id TEXT, publication_date TEXT, page_count INTEGER NOT NULL, rights TEXT NOT NULL,
  status TEXT NOT NULL, error_code TEXT, failed_pages_json TEXT NOT NULL,
  revision INTEGER NOT NULL, retired_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(document_id, source_digest)
);
CREATE TABLE IF NOT EXISTS pages (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL REFERENCES versions(id),
  pdf_index INTEGER NOT NULL, payload_json TEXT NOT NULL, UNIQUE(version_id, pdf_index)
);
CREATE TABLE IF NOT EXISTS regions (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, page_id TEXT NOT NULL, order_index INTEGER NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS values_tbl (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cells (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, table_region_id TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS anchors (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, region_id TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, subject_id TEXT NOT NULL, predicate TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS edges (
  id TEXT PRIMARY KEY, version_id TEXT NOT NULL, from_id TEXT NOT NULL, to_id TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
  id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL, version_id TEXT NOT NULL, page_index INTEGER NOT NULL, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, collection_id TEXT,
  idempotency_key TEXT NOT NULL, input_digest TEXT NOT NULL, stage TEXT NOT NULL,
  state TEXT NOT NULL, attempts INTEGER NOT NULL, heartbeat TEXT NOT NULL,
  completed INTEGER NOT NULL, total INTEGER NOT NULL, retryable INTEGER NOT NULL,
  error_code TEXT, error_message TEXT, result_ref TEXT, revision INTEGER NOT NULL,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  UNIQUE(workspace_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS outbox (
  id TEXT PRIMARY KEY, event_key TEXT NOT NULL UNIQUE, event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL, created_at TEXT NOT NULL, sent_at TEXT
);
CREATE TABLE IF NOT EXISTS idempotency (
  workspace_id TEXT NOT NULL, idempotency_key TEXT NOT NULL, request_hash TEXT NOT NULL,
  response_json TEXT NOT NULL, status_code INTEGER NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY (workspace_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS answers (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, collection_id TEXT NOT NULL,
  snapshot_id TEXT NOT NULL, status TEXT NOT NULL, payload_json TEXT NOT NULL,
  version_ids_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS datasets (
  id TEXT PRIMARY KEY, digest TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS view_plans (
  answer_id TEXT NOT NULL, revision INTEGER NOT NULL, payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL, PRIMARY KEY (answer_id, revision)
);
CREATE TABLE IF NOT EXISTS exports (
  id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, answer_id TEXT NOT NULL,
  version_ids_json TEXT NOT NULL, format TEXT NOT NULL, content_type TEXT NOT NULL,
  filename TEXT NOT NULL, object_key TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, payload_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_versions_digest ON versions(collection_id, source_digest);
CREATE INDEX IF NOT EXISTS idx_chunks_snapshot ON chunks(snapshot_id, version_id);
CREATE INDEX IF NOT EXISTS idx_claims_subject ON claims(subject_id, predicate);
CREATE INDEX IF NOT EXISTS idx_jobs_state ON jobs(state, heartbeat);
"""


class LocalRepository:
    """Thread-safe SQLite repository enforcing workspace scope, idempotency, outbox, and snapshot isolation."""

    def __init__(self, db_path: Path | str = "var/patram.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.migrate()

    def migrate(self) -> None:
        with self._lock:
            self._conn.executescript(_SQLITE_DDL)
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ---------------------------------------------------------------- idempotency
    def check_idempotency(
        self, workspace_id: UUID, key: str, payload: Any
    ) -> tuple[int, dict[str, Any]] | None:
        req_hash = canonical_digest(payload)
        with self._lock:
            row = self._conn.execute(
                "SELECT request_hash, response_json, status_code FROM idempotency WHERE workspace_id=? AND idempotency_key=?",
                (str(workspace_id), key),
            ).fetchone()
            if not row:
                return None
            if row["request_hash"] != req_hash:
                raise ApiError(
                    409, "idempotency_conflict", "Idempotency key reused with a different request payload"
                )
            return int(row["status_code"]), json.loads(row["response_json"])

    def save_idempotency(
        self, workspace_id: UUID, key: str, payload: Any, status_code: int, response: dict[str, Any]
    ) -> None:
        req_hash = canonical_digest(payload)
        with self._lock:
            self._conn.execute(
                "INSERT INTO idempotency(workspace_id, idempotency_key, request_hash, response_json, status_code, created_at) VALUES(?,?,?,?,?,?) ON CONFLICT (workspace_id,idempotency_key) DO UPDATE SET request_hash=excluded.request_hash,response_json=excluded.response_json,status_code=excluded.status_code,created_at=excluded.created_at",
                (
                    str(workspace_id),
                    key,
                    req_hash,
                    json.dumps(response, ensure_ascii=False),
                    status_code,
                    utc_now().isoformat(),
                ),
            )
            self._conn.commit()

    # ---------------------------------------------------------------- collections & snapshots
    def create_collection(self, col: Collection) -> Collection:
        with self._lock:
            self._conn.execute(
                "INSERT INTO collections(id,workspace_id,name,locale,active_snapshot_id,revision,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (
                    str(col.id),
                    str(col.workspace_id),
                    col.name,
                    col.locale,
                    str(col.active_snapshot_id) if col.active_snapshot_id else None,
                    col.revision,
                    col.created_at.isoformat(),
                    col.updated_at.isoformat(),
                ),
            )
            self._conn.commit()
        return col

    def list_collections(self, workspace_id: UUID) -> list[Collection]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM collections WHERE workspace_id=? ORDER BY created_at", (str(workspace_id),)
            ).fetchall()
        return [
            Collection(
                id=UUID(r["id"]),
                workspace_id=UUID(r["workspace_id"]),
                name=r["name"],
                locale=r["locale"],
                active_snapshot_id=UUID(r["active_snapshot_id"]) if r["active_snapshot_id"] else None,
                revision=int(r["revision"]),
                created_at=datetime.fromisoformat(r["created_at"]),
                updated_at=datetime.fromisoformat(r["updated_at"]),
            )
            for r in rows
        ]

    def get_collection(self, workspace_id: UUID, collection_id: UUID) -> Collection:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM collections WHERE id=? AND workspace_id=?",
                (str(collection_id), str(workspace_id)),
            ).fetchone()
        if not r:
            raise ApiError(404, "collection_not_found", f"Collection {collection_id} not found")
        return Collection(
            id=UUID(r["id"]),
            workspace_id=UUID(r["workspace_id"]),
            name=r["name"],
            locale=r["locale"],
            active_snapshot_id=UUID(r["active_snapshot_id"]) if r["active_snapshot_id"] else None,
            revision=int(r["revision"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )

    def create_snapshot(self, snap: Snapshot) -> Snapshot:
        with self._lock:
            self._conn.execute(
                "INSERT INTO snapshots(id,workspace_id,collection_id,version_ids_json,index_generation,model_digest,config_digest,state,coverage_json,revision,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    str(snap.id),
                    str(snap.workspace_id),
                    str(snap.collection_id),
                    json.dumps([str(v) for v in snap.version_ids]),
                    snap.index_generation,
                    snap.model_digest,
                    snap.config_digest,
                    snap.state.value,
                    json.dumps(snap.coverage),
                    snap.revision,
                    snap.created_at.isoformat(),
                    snap.updated_at.isoformat(),
                ),
            )
            self._conn.commit()
        return snap

    def activate_snapshot_atomic(
        self,
        workspace_id: UUID,
        collection_id: UUID,
        snapshot_id: UUID,
        *,
        coverage: dict[str, Any] | None = None,
        expected_revision: int | None = None,
    ) -> None:
        """Atomically supersede prior snapshot and point collection.active_snapshot_id to snapshot_id."""
        now = utc_now().isoformat()
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                self._conn.execute(
                    "UPDATE snapshots SET state=?, updated_at=?, revision=revision+1 WHERE collection_id=? AND state=?",
                    (SnapshotState.SUPERSEDED.value, now, str(collection_id), SnapshotState.ACTIVE.value),
                )
                self._conn.execute(
                    "UPDATE snapshots SET state=?, coverage_json=COALESCE(?,coverage_json), updated_at=?, revision=revision+1 WHERE id=? AND collection_id=?",
                    (
                        SnapshotState.ACTIVE.value,
                        json.dumps(coverage) if coverage is not None else None,
                        now,
                        str(snapshot_id),
                        str(collection_id),
                    ),
                )
                changed = self._conn.execute(
                    "UPDATE collections SET active_snapshot_id=?, updated_at=?, revision=revision+1 WHERE id=? AND workspace_id=? AND revision=COALESCE(?,revision)",
                    (str(snapshot_id), now, str(collection_id), str(workspace_id), expected_revision),
                )
                if changed.rowcount != 1:
                    raise ApiError(409, "stale_snapshot", "Collection changed during indexing")
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise

    def get_snapshot(self, workspace_id: UUID, snapshot_id: UUID) -> Snapshot:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM snapshots WHERE id=? AND workspace_id=?", (str(snapshot_id), str(workspace_id))
            ).fetchone()
        if not r:
            raise ApiError(404, "snapshot_not_found", f"Snapshot {snapshot_id} not found")
        return Snapshot(
            id=UUID(r["id"]),
            workspace_id=UUID(r["workspace_id"]),
            collection_id=UUID(r["collection_id"]),
            version_ids=[UUID(v) for v in json.loads(r["version_ids_json"])],
            index_generation=int(r["index_generation"]),
            model_digest=r["model_digest"],
            config_digest=r["config_digest"],
            state=SnapshotState(r["state"]),
            coverage=json.loads(r["coverage_json"]),
            revision=int(r["revision"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )

    # ---------------------------------------------------------------- documents & versions
    def upsert_document(self, doc: Document) -> Document:
        with self._lock:
            self._conn.execute(
                "INSERT INTO documents(id,workspace_id,collection_id,title,issuer,aliases_json,revision,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                (
                    str(doc.id),
                    str(doc.workspace_id),
                    str(doc.collection_id),
                    doc.title,
                    doc.issuer,
                    json.dumps(doc.aliases),
                    doc.revision,
                    doc.created_at.isoformat(),
                    doc.updated_at.isoformat(),
                ),
            )
            self._conn.commit()
        return doc

    def find_version_by_digest(self, workspace_id: UUID, collection_id: UUID, digest: str) -> Version | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM versions WHERE workspace_id=? AND collection_id=? AND source_digest=? AND status!='retired'",
                (str(workspace_id), str(collection_id), digest),
            ).fetchone()
        return self._row_to_version(r) if r else None

    def save_version(self, ver: Version) -> Version:
        with self._lock:
            self._conn.execute(
                """INSERT INTO versions(
                   id,workspace_id,collection_id,document_id,source_digest,object_key,filename,revision_label,
                   supersedes_id,publication_date,page_count,rights,status,error_code,failed_pages_json,
                   revision,retired_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET workspace_id=excluded.workspace_id,collection_id=excluded.collection_id,document_id=excluded.document_id,source_digest=excluded.source_digest,object_key=excluded.object_key,filename=excluded.filename,revision_label=excluded.revision_label,supersedes_id=excluded.supersedes_id,publication_date=excluded.publication_date,page_count=excluded.page_count,rights=excluded.rights,status=excluded.status,error_code=excluded.error_code,failed_pages_json=excluded.failed_pages_json,revision=excluded.revision,retired_at=excluded.retired_at,created_at=excluded.created_at,updated_at=excluded.updated_at""",
                (
                    str(ver.id),
                    str(ver.workspace_id),
                    str(ver.collection_id),
                    str(ver.document_id),
                    ver.source_digest,
                    ver.object_key,
                    ver.filename,
                    ver.revision_label,
                    str(ver.supersedes_id) if ver.supersedes_id else None,
                    ver.publication_date.isoformat() if ver.publication_date else None,
                    ver.page_count,
                    ver.rights,
                    ver.status.value,
                    ver.error_code,
                    json.dumps(ver.failed_pages),
                    ver.revision,
                    ver.retired_at.isoformat() if ver.retired_at else None,
                    ver.created_at.isoformat(),
                    ver.updated_at.isoformat(),
                ),
            )
            self._conn.commit()
        return ver

    def get_version(self, workspace_id: UUID, version_id: UUID, *, allow_retired: bool = False) -> Version:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM versions WHERE id=? AND workspace_id=?", (str(version_id), str(workspace_id))
            ).fetchone()
        if not r:
            raise ApiError(404, "version_not_found", f"Version {version_id} not found")
        ver = self._row_to_version(r)
        if ver.status == VersionStatus.RETIRED and not allow_retired:
            raise ApiError(404, "version_retired", f"Version {version_id} has been retired")
        return ver

    def list_versions(self, workspace_id: UUID, collection_id: UUID) -> list[Version]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM versions WHERE workspace_id=? AND collection_id=? ORDER BY created_at DESC",
                (str(workspace_id), str(collection_id)),
            ).fetchall()
        return [self._row_to_version(r) for r in rows]

    def retire_version(self, workspace_id: UUID, version_id: UUID) -> Version:
        """Immediately tombstone version, block reads, purge index chunks & invalidate derived answers."""
        ver, _ = self.retire_version_with_purge_plan(workspace_id, version_id)
        return ver

    def retire_version_with_purge_plan(
        self, workspace_id: UUID, version_id: UUID
    ) -> tuple[Version, list[str]]:
        """Tombstone version, remove dependent DB rows, and return object keys safe to purge."""
        ver = self.get_version(workspace_id, version_id, allow_retired=True)
        now = utc_now()
        candidate_keys: set[str] = {ver.object_key} if ver.object_key else set()
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                page_rows = self._conn.execute(
                    "SELECT pdf_index FROM pages WHERE version_id=?", (str(version_id),)
                ).fetchall()
                for pr in page_rows:
                    candidate_keys.add(f"rendered/{version_id}/p{int(pr['pdf_index']):04d}.png")
                self._conn.execute(
                    "UPDATE versions SET status=?, retired_at=?, updated_at=?, revision=revision+1 WHERE id=? AND workspace_id=?",
                    (
                        VersionStatus.RETIRED.value,
                        now.isoformat(),
                        now.isoformat(),
                        str(version_id),
                        str(workspace_id),
                    ),
                )
                self._conn.execute("DELETE FROM chunks WHERE version_id=?", (str(version_id),))
                # Invalidate answers & exports referencing retired version
                ans_rows = self._conn.execute(
                    "SELECT id, version_ids_json FROM answers WHERE workspace_id=?", (str(workspace_id),)
                ).fetchall()
                for ar in ans_rows:
                    vids = json.loads(ar["version_ids_json"])
                    if str(version_id) in vids:
                        exp_rows = self._conn.execute(
                            "SELECT object_key FROM exports WHERE answer_id=?", (ar["id"],)
                        ).fetchall()
                        for er in exp_rows:
                            if er["object_key"]:
                                candidate_keys.add(str(er["object_key"]))
                        self._conn.execute("DELETE FROM view_plans WHERE answer_id=?", (ar["id"],))
                        self._conn.execute("DELETE FROM exports WHERE answer_id=?", (ar["id"],))
                        self._conn.execute("DELETE FROM answers WHERE id=?", (ar["id"],))
                # Catch any orphaned export rows referencing this version directly
                direct_exports = self._conn.execute(
                    "SELECT id, object_key, version_ids_json FROM exports WHERE workspace_id=?",
                    (str(workspace_id),),
                ).fetchall()
                for er in direct_exports:
                    if str(version_id) in json.loads(er["version_ids_json"]):
                        if er["object_key"]:
                            candidate_keys.add(str(er["object_key"]))
                        self._conn.execute("DELETE FROM exports WHERE id=?", (er["id"],))
                still_used: set[str] = set()
                for lr in self._conn.execute(
                    "SELECT object_key FROM versions WHERE status != ?", (VersionStatus.RETIRED.value,)
                ).fetchall():
                    if lr["object_key"]:
                        still_used.add(str(lr["object_key"]))
                for er in self._conn.execute("SELECT object_key FROM exports").fetchall():
                    if er["object_key"]:
                        still_used.add(str(er["object_key"]))
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
        purge_keys = sorted(k for k in candidate_keys if k and k not in still_used)
        return ver.model_copy(update={"status": VersionStatus.RETIRED, "retired_at": now}), purge_keys

    @staticmethod
    def _row_to_version(r: sqlite3.Row) -> Version:
        from datetime import date

        return Version(
            id=UUID(r["id"]),
            workspace_id=UUID(r["workspace_id"]),
            collection_id=UUID(r["collection_id"]),
            document_id=UUID(r["document_id"]),
            source_digest=r["source_digest"],
            object_key=r["object_key"],
            filename=r["filename"],
            revision_label=r["revision_label"],
            supersedes_id=UUID(r["supersedes_id"]) if r["supersedes_id"] else None,
            publication_date=date.fromisoformat(r["publication_date"]) if r["publication_date"] else None,
            page_count=int(r["page_count"]),
            rights=r["rights"],
            status=VersionStatus(r["status"]),
            error_code=r["error_code"],
            failed_pages=json.loads(r["failed_pages_json"]),
            revision=int(r["revision"]),
            retired_at=datetime.fromisoformat(r["retired_at"]) if r["retired_at"] else None,
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )

    # ---------------------------------------------------------------- evidence records
    def save_evidence_bundle(
        self,
        version_id: UUID,
        *,
        pages: list[Page] | tuple[Page, ...] = (),
        regions: list[Region] | tuple[Region, ...] = (),
        values: list[Value] | tuple[Value, ...] = (),
        cells: list[Cell] | tuple[Cell, ...] = (),
        anchors: list[Anchor] | tuple[Anchor, ...] = (),
        claims: list[Claim] | tuple[Claim, ...] = (),
        edges: list[Edge] | tuple[Edge, ...] = (),
        chunks: list[Chunk] | tuple[Chunk, ...] = (),
    ) -> None:
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                for p in pages:
                    self._conn.execute(
                        "INSERT INTO pages(id,version_id,pdf_index,payload_json) VALUES(?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,pdf_index=excluded.pdf_index,payload_json=excluded.payload_json",
                        (str(p.id), str(version_id), p.pdf_index, p.model_dump_json()),
                    )
                for reg in regions:
                    self._conn.execute(
                        "INSERT INTO regions(id,version_id,page_id,order_index,payload_json) VALUES(?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,page_id=excluded.page_id,order_index=excluded.order_index,payload_json=excluded.payload_json",
                        (
                            str(reg.id),
                            str(version_id),
                            str(reg.page_id),
                            reg.order_index,
                            reg.model_dump_json(),
                        ),
                    )
                for v in values:
                    self._conn.execute(
                        "INSERT INTO values_tbl(id,version_id,payload_json) VALUES(?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,payload_json=excluded.payload_json",
                        (str(v.id), str(version_id), v.model_dump_json()),
                    )
                for c in cells:
                    self._conn.execute(
                        "INSERT INTO cells(id,version_id,table_region_id,payload_json) VALUES(?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,table_region_id=excluded.table_region_id,payload_json=excluded.payload_json",
                        (str(c.id), str(version_id), str(c.table_region_id), c.model_dump_json()),
                    )
                for a in anchors:
                    self._conn.execute(
                        "INSERT INTO anchors(id,version_id,region_id,payload_json) VALUES(?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,region_id=excluded.region_id,payload_json=excluded.payload_json",
                        (str(a.id), str(version_id), str(a.region_id), a.model_dump_json()),
                    )
                for cl in claims:
                    self._conn.execute(
                        "INSERT INTO claims(id,version_id,subject_id,predicate,payload_json) VALUES(?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,subject_id=excluded.subject_id,predicate=excluded.predicate,payload_json=excluded.payload_json",
                        (str(cl.id), str(version_id), cl.subject_id, cl.predicate, cl.model_dump_json()),
                    )
                for e in edges:
                    self._conn.execute(
                        "INSERT INTO edges(id,version_id,from_id,to_id,payload_json) VALUES(?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET version_id=excluded.version_id,from_id=excluded.from_id,to_id=excluded.to_id,payload_json=excluded.payload_json",
                        (str(e.id), str(version_id), str(e.from_id), str(e.to_id), e.model_dump_json()),
                    )
                for ch in chunks:
                    self._conn.execute(
                        "INSERT INTO chunks(id,snapshot_id,version_id,page_index,payload_json) VALUES(?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET snapshot_id=excluded.snapshot_id,version_id=excluded.version_id,page_index=excluded.page_index,payload_json=excluded.payload_json",
                        (
                            str(ch.id),
                            str(ch.snapshot_id),
                            str(ch.version_id),
                            ch.page_index,
                            ch.model_dump_json(),
                        ),
                    )
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise

    def get_pages(self, version_id: UUID) -> list[Page]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM pages WHERE version_id=? ORDER BY pdf_index", (str(version_id),)
            ).fetchall()
        return [Page.model_validate_json(r["payload_json"]) for r in rows]

    def get_chunks_for_snapshot(self, snapshot_id: UUID) -> list[Chunk]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM chunks WHERE snapshot_id=?", (str(snapshot_id),)
            ).fetchall()
        return [Chunk.model_validate_json(r["payload_json"]) for r in rows]

    def get_claims_for_versions(self, version_ids: list[UUID]) -> list[Claim]:
        if not version_ids:
            return []
        ph = ",".join("?" for _ in version_ids)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT payload_json FROM claims WHERE version_id IN ({ph})", [str(v) for v in version_ids]
            ).fetchall()
        return [Claim.model_validate_json(r["payload_json"]) for r in rows]

    def get_values_for_versions(self, version_ids: list[UUID]) -> dict[str, Value]:
        if not version_ids:
            return {}
        ph = ",".join("?" for _ in version_ids)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT id, payload_json FROM values_tbl WHERE version_id IN ({ph})",
                [str(v) for v in version_ids],
            ).fetchall()
        return {r["id"]: Value.model_validate_json(r["payload_json"]) for r in rows}

    def get_anchors_for_versions(self, version_ids: list[UUID]) -> dict[str, Anchor]:
        if not version_ids:
            return {}
        ph = ",".join("?" for _ in version_ids)
        with self._lock:
            rows = self._conn.execute(
                f"SELECT id, payload_json FROM anchors WHERE version_id IN ({ph})",
                [str(v) for v in version_ids],
            ).fetchall()
        return {r["id"]: Anchor.model_validate_json(r["payload_json"]) for r in rows}

    # ---------------------------------------------------------------- jobs & outbox
    def create_job_with_outbox(self, job: Job, event: OutboxEvent) -> Job:
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                self._conn.execute(
                    """INSERT INTO jobs(id,workspace_id,collection_id,idempotency_key,input_digest,stage,state,attempts,
                       heartbeat,completed,total,retryable,error_code,error_message,result_ref,revision,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        str(job.id),
                        str(job.workspace_id),
                        str(job.collection_id) if job.collection_id else None,
                        job.idempotency_key,
                        job.input_digest,
                        job.stage,
                        job.state.value,
                        job.attempts,
                        job.heartbeat.isoformat(),
                        job.completed,
                        job.total,
                        int(job.retryable),
                        job.error_code,
                        job.error_message,
                        job.result_ref,
                        job.revision,
                        job.created_at.isoformat(),
                        job.updated_at.isoformat(),
                    ),
                )
                self._conn.execute(
                    "INSERT INTO outbox(id,event_key,event_type,payload_json,created_at,sent_at) VALUES(?,?,?,?,?,?)",
                    (
                        str(event.id),
                        event.event_key,
                        event.event_type,
                        json.dumps(event.payload),
                        event.created_at.isoformat(),
                        None,
                    ),
                )
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
        return job

    def update_job(self, job: Job) -> Job:
        now = utc_now()
        updated = job.model_copy(update={"updated_at": now, "heartbeat": now, "revision": job.revision + 1})
        with self._lock:
            self._conn.execute(
                """UPDATE jobs SET stage=?, state=?, attempts=?, heartbeat=?, completed=?, total=?,
                   retryable=?, error_code=?, error_message=?, result_ref=?, revision=?, updated_at=? WHERE id=?""",
                (
                    updated.stage,
                    updated.state.value,
                    updated.attempts,
                    updated.heartbeat.isoformat(),
                    updated.completed,
                    updated.total,
                    int(updated.retryable),
                    updated.error_code,
                    updated.error_message,
                    updated.result_ref,
                    updated.revision,
                    updated.updated_at.isoformat(),
                    str(updated.id),
                ),
            )
            self._conn.commit()
        return updated

    def get_job(self, workspace_id: UUID, job_id: UUID) -> Job:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM jobs WHERE id=? AND workspace_id=?", (str(job_id), str(workspace_id))
            ).fetchone()
        if not r:
            raise ApiError(404, "job_not_found", f"Job {job_id} not found")
        return Job(
            id=UUID(r["id"]),
            workspace_id=UUID(r["workspace_id"]),
            collection_id=UUID(r["collection_id"]) if r["collection_id"] else None,
            idempotency_key=r["idempotency_key"],
            input_digest=r["input_digest"],
            stage=r["stage"],
            state=JobState(r["state"]),
            attempts=int(r["attempts"]),
            heartbeat=datetime.fromisoformat(r["heartbeat"]),
            completed=int(r["completed"]),
            total=int(r["total"]),
            retryable=bool(r["retryable"]),
            error_code=r["error_code"],
            error_message=r["error_message"],
            result_ref=r["result_ref"],
            revision=int(r["revision"]),
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r["updated_at"]),
        )

    def reclaim_stale_leases(self, lease_seconds: int = 120) -> int:
        cutoff = (utc_now() - timedelta(seconds=lease_seconds)).isoformat()
        with self._lock:
            cur = self._conn.execute(
                "UPDATE jobs SET state=?, updated_at=? WHERE state=? AND heartbeat < ?",
                (JobState.RETRY_WAIT.value, utc_now().isoformat(), JobState.RUNNING.value, cutoff),
            )
            self._conn.commit()
            return cur.rowcount

    def pending_outbox(self) -> list[OutboxEvent]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM outbox WHERE sent_at IS NULL ORDER BY created_at"
            ).fetchall()
        return [
            OutboxEvent(
                id=UUID(r["id"]),
                event_key=r["event_key"],
                event_type=r["event_type"],
                payload=json.loads(r["payload_json"]),
                created_at=datetime.fromisoformat(r["created_at"]),
            )
            for r in rows
        ]

    # ---------------------------------------------------------------- answers, datasets, views, exports
    def save_answer(
        self, workspace_id: UUID, collection_id: UUID, answer: Answer, version_ids: list[str]
    ) -> Answer:
        with self._lock:
            self._conn.execute(
                "INSERT INTO answers(id,workspace_id,collection_id,snapshot_id,status,payload_json,version_ids_json,created_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET workspace_id=excluded.workspace_id,collection_id=excluded.collection_id,snapshot_id=excluded.snapshot_id,status=excluded.status,payload_json=excluded.payload_json,version_ids_json=excluded.version_ids_json,created_at=excluded.created_at",
                (
                    str(answer.id),
                    str(workspace_id),
                    str(collection_id),
                    answer.snapshot_id,
                    answer.status.value,
                    answer.model_dump_json(),
                    json.dumps(version_ids),
                    answer.created_at.isoformat(),
                ),
            )
            self._conn.commit()
        return answer

    def get_answer(self, workspace_id: UUID, answer_id: UUID) -> tuple[Answer, list[str]]:
        with self._lock:
            r = self._conn.execute(
                "SELECT payload_json, version_ids_json FROM answers WHERE id=? AND workspace_id=?",
                (str(answer_id), str(workspace_id)),
            ).fetchone()
        if not r:
            raise ApiError(404, "answer_not_found", f"Answer {answer_id} not found")
        vids = json.loads(r["version_ids_json"])
        for vid in vids:
            self.get_version(workspace_id, UUID(vid))  # recheck retirement on delivery
        return Answer.model_validate_json(r["payload_json"]), vids

    def save_dataset(self, ds: Dataset) -> Dataset:
        if not ds.digest:
            ds = ds.model_copy(update={"digest": ds.compute_digest()})
        with self._lock:
            self._conn.execute(
                "INSERT INTO datasets(id,digest,payload_json,created_at) VALUES(?,?,?,?) ON CONFLICT (id) DO UPDATE SET digest=excluded.digest,payload_json=excluded.payload_json,created_at=excluded.created_at",
                (ds.id, ds.digest, ds.model_dump_json(), utc_now().isoformat()),
            )
            self._conn.commit()
        return ds

    def get_dataset(self, dataset_id: str) -> Dataset:
        with self._lock:
            r = self._conn.execute("SELECT payload_json FROM datasets WHERE id=?", (dataset_id,)).fetchone()
        if not r:
            raise ApiError(404, "dataset_not_found", f"Dataset {dataset_id} not found")
        return Dataset.model_validate_json(r["payload_json"])

    def save_view_plan(self, answer_id: UUID, plan: ViewPlan) -> ViewPlan:
        with self._lock:
            self._conn.execute(
                "INSERT INTO view_plans(answer_id,revision,payload_json,created_at) VALUES(?,?,?,?) ON CONFLICT (answer_id,revision) DO UPDATE SET payload_json=excluded.payload_json,created_at=excluded.created_at",
                (str(answer_id), plan.revision, plan.model_dump_json(), utc_now().isoformat()),
            )
            self._conn.commit()
        return plan

    def get_latest_view_plan(self, answer_id: UUID) -> ViewPlan | None:
        with self._lock:
            r = self._conn.execute(
                "SELECT payload_json FROM view_plans WHERE answer_id=? ORDER BY revision DESC LIMIT 1",
                (str(answer_id),),
            ).fetchone()
        return ViewPlan.model_validate_json(r["payload_json"]) if r else None

    def next_view_revision(self, answer_id: UUID) -> int:
        with self._lock:
            r = self._conn.execute(
                "SELECT COALESCE(MAX(revision), 0) AS m FROM view_plans WHERE answer_id=?", (str(answer_id),)
            ).fetchone()
        return int(r["m"]) + 1

    def save_export(
        self,
        workspace_id: UUID,
        answer_id: UUID,
        version_ids: list[str],
        fmt: str,
        content_type: str,
        filename: str,
        object_key: str,
    ) -> str:
        eid = str(new_uuid())
        with self._lock:
            self._conn.execute(
                "INSERT INTO exports(id,workspace_id,answer_id,version_ids_json,format,content_type,filename,object_key,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    eid,
                    str(workspace_id),
                    str(answer_id),
                    json.dumps(version_ids),
                    fmt,
                    content_type,
                    filename,
                    object_key,
                    utc_now().isoformat(),
                ),
            )
            self._conn.commit()
        return eid

    def get_export(self, workspace_id: UUID, export_id: str) -> dict[str, Any]:
        with self._lock:
            r = self._conn.execute(
                "SELECT * FROM exports WHERE id=? AND workspace_id=?", (export_id, str(workspace_id))
            ).fetchone()
        if not r:
            raise ApiError(404, "export_not_found", f"Export {export_id} not found")
        for vid in json.loads(r["version_ids_json"]):
            self.get_version(workspace_id, UUID(vid))  # recheck retirement/access on download
        return dict(r)
