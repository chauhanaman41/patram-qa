"""Unicode NFC normalization, Indic digits, zero-width stripping, and reversible offset maps."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

INDIC_DIGIT_TRANS = str.maketrans(
    "०१२३४५६७८९"  # Devanagari (hi/mr)
    "০১২৩৪৫৬৭৮৯"  # Bengali
    "௦௧௨௩௪௫௬௭௮௯"  # Tamil
    "౦౧౨౩౪౫౬౭౮౯",  # Telugu
    "0123456789" * 4,
)
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")
_WS_RE = re.compile(r"\s+")


def strip_zero_width(text: str) -> str:
    return _ZERO_WIDTH_RE.sub("", text)


@dataclass(frozen=True)
class NormalizedText:
    raw: str
    normalized: str
    digits_ascii: str
    char_map: list[int] = field(default_factory=list)  # normalized index -> raw index


def normalize_query(raw: str) -> NormalizedText:
    """Keep raw text verbatim; produce normalized copy with NFC, ASCII digits, collapsed spaces, and index map."""
    nfc_raw = unicodedata.normalize("NFC", raw)
    out_chars: list[str] = []
    char_map: list[int] = []
    prev_space = True
    for i, ch in enumerate(nfc_raw):
        if _ZERO_WIDTH_RE.match(ch):
            continue
        mapped = ch.translate(INDIC_DIGIT_TRANS)
        if mapped.isspace():
            if not prev_space:
                out_chars.append(" ")
                char_map.append(i)
                prev_space = True
            continue
        prev_space = False
        out_chars.append(mapped)
        char_map.append(i)
    if out_chars and out_chars[-1] == " ":
        out_chars.pop()
        char_map.pop()
    norm = "".join(out_chars)
    return NormalizedText(raw=raw, normalized=norm, digits_ascii=norm, char_map=char_map)
