"""Shared strict base model, canonical JSON serialization, and SHA-256 digests."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DECIMAL_RE = re.compile(r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")

Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
DecimalStr = Annotated[str, Field(pattern=r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")]


def new_uuid() -> uuid.UUID:
    return uuid.uuid4()


def utc_now() -> datetime:
    return datetime.now(UTC)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def decimal_to_canonical_str(value: Decimal | int | str) -> str:
    """Serialize Decimal/int/numeric string to unambiguous plain decimal string."""
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid decimal")
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal value: {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Non-finite decimal value: {value!r}")
    if dec == 0:
        return "0"
    rendered = format(dec, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    if rendered in ("", "-0"):
        return "0"
    return rendered


def _normalize_for_json(obj: Any) -> Any:
    if isinstance(obj, BaseModel):
        return _normalize_for_json(obj.model_dump(mode="python"))
    if isinstance(obj, dict):
        return {
            nfc(str(k)): _normalize_for_json(v)
            for k, v in sorted(obj.items(), key=lambda kv: nfc(str(kv[0])))
        }
    if isinstance(obj, (list, tuple)):
        return [_normalize_for_json(v) for v in obj]
    if isinstance(obj, Decimal):
        return decimal_to_canonical_str(obj)
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, datetime):
        dt = obj.astimezone(UTC) if obj.tzinfo is not None else obj.replace(tzinfo=UTC)
        return dt.isoformat().replace("+00:00", "Z")
    if isinstance(obj, str):
        return nfc(obj)
    return obj


def canonical_json(obj: Any) -> str:
    """Canonical UTF-8 JSON with sorted keys, NFC strings, and unambiguous decimals."""
    normalized = _normalize_for_json(obj)
    return json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    """Full SHA-256 hex digest of bytes or canonical JSON derivative."""
    if isinstance(obj, (bytes, bytearray)):
        return hashlib.sha256(obj).hexdigest()
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


class CanonicalModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=False,
        populate_by_name=True,
        str_strip_whitespace=False,
    )

    def to_canonical_json(self) -> str:
        return canonical_json(self)

    def canonical_sha256(self) -> str:
        return canonical_digest(self)


class NormalizedBox(CanonicalModel):
    """Axis-aligned box in canonical visible CropBox frame [0, 1], top-left origin."""

    x0: float = Field(ge=0.0, le=1.0)
    y0: float = Field(ge=0.0, le=1.0)
    x1: float = Field(ge=0.0, le=1.0)
    y1: float = Field(ge=0.0, le=1.0)

    @field_validator("x1")
    @classmethod
    def check_x1(cls, v: float, info: Any) -> float:
        x0 = info.data.get("x0")
        if x0 is not None and v < x0:
            raise ValueError(f"x1 ({v}) must be >= x0 ({x0})")
        return v

    @field_validator("y1")
    @classmethod
    def check_y1(cls, v: float, info: Any) -> float:
        y0 = info.data.get("y0")
        if y0 is not None and v < y0:
            raise ValueError(f"y1 ({v}) must be >= y0 ({y0})")
        return v

    def as_list(self) -> list[float]:
        return [self.x0, self.y0, self.x1, self.y1]

    def area(self) -> float:
        return max(0.0, self.x1 - self.x0) * max(0.0, self.y1 - self.y0)

    def iou(self, other: NormalizedBox) -> float:
        ix0 = max(self.x0, other.x0)
        iy0 = max(self.y0, other.y0)
        ix1 = min(self.x1, other.x1)
        iy1 = min(self.y1, other.y1)
        inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
        union = self.area() + other.area() - inter
        return inter / union if union > 0.0 else 0.0

    @classmethod
    def from_list(cls, coords: list[float] | tuple[float, float, float, float]) -> NormalizedBox:
        if len(coords) != 4:
            raise ValueError("Box must have 4 coordinates [x0, y0, x1, y1]")
        return cls(x0=coords[0], y0=coords[1], x1=coords[2], y1=coords[3])

    def to_polygon(self) -> Polygon:
        return Polygon(
            points=[(self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)]
        )


class Polygon(CanonicalModel):
    points: list[tuple[float, float]] = Field(min_length=3)

    @field_validator("points")
    @classmethod
    def check_bounds(cls, pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        for x, y in pts:
            if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                raise ValueError(f"Polygon point ({x}, {y}) outside canonical [0, 1] range")
        return pts

    def bbox(self) -> NormalizedBox:
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return NormalizedBox(x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys))
