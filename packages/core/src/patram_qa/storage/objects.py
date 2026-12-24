"""Immutable SHA-256 content-addressed object store (local filesystem + S3/MinIO config)."""

from __future__ import annotations

import hashlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class S3ObjectStoreConfig:
    endpoint: str
    bucket: str
    access_key: str = ""
    secret_key: str = ""


class LocalObjectStore:
    """Atomic temp-write + SHA-256 digest verification + path-traversal-safe local object store."""

    def __init__(self, root: Path | str = "var/objects") -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        clean = key.lstrip("/").replace("\\", "/")
        if ".." in clean.split("/"):
            raise ValueError(f"Illegal object key: {key}")
        dest = (self.root / clean).resolve()
        if not dest.is_relative_to(self.root) or dest == self.root:
            raise ValueError(f"Object key escaped root: {key}")
        return dest

    def put_bytes(self, key: str, data: bytes, *, expected_sha256: str | None = None) -> str:
        digest = hashlib.sha256(data).hexdigest()
        if expected_sha256 and digest != expected_sha256:
            raise ValueError(f"Digest mismatch: expected {expected_sha256}, got {digest}")
        dest = self._safe_path(key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            existing = hashlib.sha256(dest.read_bytes()).hexdigest()
            if existing == digest:
                return digest
        fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp_name, dest)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return digest

    def put_immutable(self, data: bytes, ext: str = "bin") -> tuple[str, str]:
        digest = hashlib.sha256(data).hexdigest()
        key = f"sha256/{digest[:2]}/{digest[2:4]}/{digest}.{ext}"
        self.put_bytes(key, data, expected_sha256=digest)
        return key, digest

    def get_bytes(self, key: str) -> bytes:
        dest = self._safe_path(key)
        if not dest.exists():
            raise FileNotFoundError(key)
        return dest.read_bytes()

    def exists(self, key: str) -> bool:
        return self._safe_path(key).exists()

    def delete(self, key: str) -> bool:
        dest = self._safe_path(key)
        if dest.exists():
            dest.unlink()
            return True
        return False
