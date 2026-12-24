"""Serialized single-GPU request scheduler."""

from __future__ import annotations

import threading
from contextlib import contextmanager


class SerialGPUScheduler:
    def __init__(self, concurrency: int = 1) -> None:
        self._sem = threading.BoundedSemaphore(max(1, concurrency))

    @contextmanager
    def acquire(self, timeout: float = 180.0):
        ok = self._sem.acquire(timeout=timeout)
        if not ok:
            raise TimeoutError("GPU request queue timeout")
        try:
            yield
        finally:
            self._sem.release()
