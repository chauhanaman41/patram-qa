"""Worker lease reclamation and dead-letter recovery."""

from __future__ import annotations

from patram_qa.storage.sqlite_local import LocalRepository

from .queues import LEASE_TIMEOUT_SECONDS


def reclaim_expired_jobs(repo: LocalRepository, lease_seconds: int = LEASE_TIMEOUT_SECONDS) -> int:
    return repo.reclaim_stale_leases(lease_seconds=lease_seconds)
