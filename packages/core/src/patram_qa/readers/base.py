"""Reader interface and immutable response record."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ReaderRequest:
    task: str  # page, region, table, chart, ground, verify
    image_refs: list[str]
    image_bytes: list[bytes] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    prompt_revision: str = "v1"
    schema_id: str = "default"
    max_input_tokens: int = 28672
    max_output_tokens: int = 4096
    transforms: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class ReaderResponse:
    task: str
    payload: dict[str, Any]
    raw_text: str
    raw_artifact_digest: str
    model_id: str
    model_revision: str
    adapter_revision: str | None
    geometry_provider: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    errors: list[str] = field(default_factory=list)
    repair_attempted: bool = False
    transforms: list[dict[str, Any]] = field(default_factory=list)


class Reader(Protocol):
    model_id: str
    model_revision: str

    def read(self, request: ReaderRequest) -> ReaderResponse: ...
