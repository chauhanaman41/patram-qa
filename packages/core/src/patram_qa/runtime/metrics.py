"""Lightweight in-process metrics collector."""

from __future__ import annotations

import threading
from collections import defaultdict


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[str, int] = defaultdict(int)
        self._timings: dict[str, list[float]] = defaultdict(list)

    def inc(self, name: str, delta: int = 1) -> None:
        with self._lock:
            self._counters[name] += delta

    def observe_ms(self, name: str, value_ms: float) -> None:
        with self._lock:
            self._timings[name].append(float(value_ms))

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            timings = {}
            for k, vals in self._timings.items():
                if not vals:
                    continue
                s = sorted(vals)
                p50 = s[len(s) // 2]
                p95 = s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]
                timings[k] = {"count": len(s), "p50_ms": p50, "p95_ms": p95}
            return {"counters": dict(self._counters), "timings": timings}
