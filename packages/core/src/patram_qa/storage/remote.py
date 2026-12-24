"""PostgreSQL persistence for the shared repository queries and S3 object IO."""

from __future__ import annotations

import hashlib
import threading
from pathlib import Path
from typing import Any

from .objects import LocalObjectStore, S3ObjectStoreConfig
from .sqlite_local import _SQLITE_DDL, LocalRepository


class _PgSession:
    def __init__(self, url: str):
        import psycopg
        from psycopg.rows import dict_row

        self.db = psycopg.connect(
            url.replace("postgresql+psycopg://", "postgresql://", 1),
            autocommit=True,
            row_factory=dict_row,
            connect_timeout=10,
        )
        self.db.execute("CREATE SCHEMA IF NOT EXISTS patram_v1")
        self.db.execute("SET search_path TO patram_v1")

    def execute(self, query: str, args: Any = ()) -> Any:
        # All repository SQL uses positional placeholders. Values remain bound by psycopg.
        return self.db.execute(query.replace("?", "%s"), args)

    def commit(self) -> None:
        if self.db.info.transaction_status:
            self.db.execute("COMMIT")

    def rollback(self) -> None:
        if self.db.info.transaction_status:
            self.db.execute("ROLLBACK")

    def close(self) -> None:
        self.db.close()


class PostgresRepository(LocalRepository):
    def __init__(self, url: str):
        self.db_path = Path("patram_v1")
        self._lock = threading.RLock()
        self._conn: Any = _PgSession(url)
        self.migrate()

    def migrate(self) -> None:
        with self._lock, self._conn.db.transaction():
            self._conn.db.execute("SELECT pg_advisory_xact_lock(1507001)")
            for stmt in _SQLITE_DDL.split(";"):
                if stmt.strip() and not stmt.strip().startswith("PRAGMA"):
                    self._conn.db.execute(stmt)


class S3ObjectStore(LocalObjectStore):
    def __init__(self, cfg: S3ObjectStoreConfig):
        import boto3

        if not cfg.endpoint or not cfg.bucket:
            raise ValueError("S3 endpoint and bucket required")
        self.client = boto3.client(
            "s3",
            endpoint_url=cfg.endpoint,
            aws_access_key_id=cfg.access_key or None,
            aws_secret_access_key=cfg.secret_key or None,
            region_name="us-east-1",
        )
        self.bucket = cfg.bucket

    def _args(self, key: str) -> dict[str, str]:
        if "\\" in key or any(part in {"", ".", ".."} for part in key.split("/")):
            raise ValueError("Invalid object key")
        return {"Bucket": self.bucket, "Key": key}

    def put_bytes(self, key: str, data: bytes, *, expected_sha256: str | None = None) -> str:
        digest = hashlib.sha256(data).hexdigest()
        if expected_sha256 and digest != expected_sha256:
            raise ValueError("Digest mismatch")
        self.client.put_object(**self._args(key), Body=data, Metadata={"sha256": digest})
        return digest

    def get_bytes(self, key: str) -> bytes:
        try:
            obj = self.client.get_object(**self._args(key))
        except self.client.exceptions.NoSuchKey as err:
            raise FileNotFoundError(key) from err
        with obj["Body"] as stream:
            data = stream.read()
        if hashlib.sha256(data).hexdigest() != obj["Metadata"].get("sha256"):
            raise ValueError("Stored object digest mismatch")
        return data

    def exists(self, key: str) -> bool:
        from botocore.exceptions import ClientError

        try:
            self.client.head_object(**self._args(key))
        except ClientError as err:
            if err.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return False
            raise
        return True

    def delete(self, key: str) -> bool:
        if not self.exists(key):
            return False
        self.client.delete_object(**self._args(key))
        return True
