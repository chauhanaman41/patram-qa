"""Celery queue topology (ingest, read, index, export, retire)."""

QUEUES = ("ingest", "read", "index", "export", "retire")
DEFAULT_RETRY_DELAYS_SECONDS = (5, 20)
HEARTBEAT_INTERVAL_SECONDS = 15
LEASE_TIMEOUT_SECONDS = 120
