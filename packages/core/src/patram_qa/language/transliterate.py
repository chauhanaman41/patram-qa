"""Selective transliteration for uncertain Latin-script Indic spans, protecting acronyms and codes."""

from __future__ import annotations

import re

from .glossary import ScopedGlossary

_ACRONYM_OR_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9\-/]*$")
_COMMON_CODE_MIX_MAP: dict[str, str] = {
    "varuvai": "revenue",
    "aadayam": "revenue",
    "rajswa": "revenue",
    "badha": "increase",
    "kitna": "how much",
    "kitni": "how much",
    "evvalavu": "how much",
    "entha": "how much",
    "batao": "tell",
    "sollu": "tell",
    "cheppu": "tell",
    "mahasool": "revenue",
}


def transliterate_uncertain_spans(
    tokens: list[str],
    glossary: ScopedGlossary,
    *,
    issuer: str = "*",
) -> dict[str, str]:
    """Return mapping only for uncertain code-mixed words; never alter Latin acronyms or codes."""
    known_surface = {
        s.casefold(): e.english
        for e in glossary.in_scope(issuer)
        for s in (*e.surface_forms, *e.reviewed_inflections)
    }
    out: dict[str, str] = {}
    for tok in tokens:
        if _ACRONYM_OR_CODE_RE.match(tok):
            continue
        low = tok.casefold().strip("?,.")
        if low in _COMMON_CODE_MIX_MAP:
            out[tok] = _COMMON_CODE_MIX_MAP[low]
        elif low in known_surface and low != known_surface[low].casefold():
            out[tok] = known_surface[low]
    return out
