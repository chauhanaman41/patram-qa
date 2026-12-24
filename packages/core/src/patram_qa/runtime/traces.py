"""Redacted structured stage tracer writing JSONL trace logs keyed by trace_id."""

from __future__ import annotations

import json
import threading
from collections import defaultdict
from pathlib import Path

from patram_qa.contracts.events import StageTraceEvent


class TraceStore:
    def __init__(self, log_path: Path | str | None = None) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, list[StageTraceEvent]] = defaultdict(list)
        self._log_path = Path(log_path) if log_path else None
        if self._log_path:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event: StageTraceEvent) -> StageTraceEvent:
        with self._lock:
            self._events[event.trace_id].append(event)
            if self._log_path:
                with self._log_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(event.model_dump(mode="json"), ensure_ascii=False) + "\n")
        return event

    def get(self, trace_id: str) -> list[StageTraceEvent]:
        with self._lock:
            return list(self._events.get(trace_id, []))

    def all_events(self) -> list[StageTraceEvent]:
        with self._lock:
            return [ev for evs in self._events.values() for ev in evs]
