"""Reversible longest-match morphology lookup over reviewed surface forms and valid inflections (C10)."""

from __future__ import annotations

from dataclasses import dataclass

from .glossary import GlossaryEntry, ScopedGlossary
from .normalize import strip_zero_width


@dataclass(frozen=True)
class MorphologyResult:
    surface: str
    canonical_id: str | None
    english: str | None
    match_kind: str  # exact, reviewed_inflection, valid_suffix, unknown, ambiguous
    authorizes_entity_check: bool
    alternatives: list[str]


def resolve_surface_and_inflection(
    span: str,
    glossary: ScopedGlossary,
    *,
    issuer: str = "*",
) -> MorphologyResult:
    """Resolve exact surface forms before reviewed inflections; unknown stems NEVER authorize an entity check."""
    cleaned = strip_zero_width(span).strip()
    low = cleaned.casefold()
    entries = glossary.in_scope(issuer)

    # 1. Exact longest-match surface form
    exact_hits: list[GlossaryEntry] = []
    for e in entries:
        if any(strip_zero_width(s).casefold() == low for s in e.surface_forms):
            exact_hits.append(e)
    if len(exact_hits) == 1:
        e = exact_hits[0]
        return MorphologyResult(cleaned, e.canonical_id, e.english, "exact", True, [])
    if len(exact_hits) > 1:
        return MorphologyResult(cleaned, None, None, "ambiguous", False, [e.canonical_id for e in exact_hits])

    # 2. Exact reviewed inflection
    infl_hits: list[GlossaryEntry] = []
    for e in entries:
        if any(strip_zero_width(inf).casefold() == low for inf in e.reviewed_inflections):
            infl_hits.append(e)
    if len(infl_hits) == 1:
        e = infl_hits[0]
        return MorphologyResult(cleaned, e.canonical_id, e.english, "reviewed_inflection", True, [])
    if len(infl_hits) > 1:
        return MorphologyResult(cleaned, None, None, "ambiguous", False, [e.canonical_id for e in infl_hits])

    # 3. Reviewed suffix/postposition stripping only when mapping to a UNIQUE in-scope entry
    #    Recall expansion ONLY: cannot by itself satisfy a hard entity check.
    suffix_hits: list[GlossaryEntry] = []
    for e in entries:
        for base in sorted(e.surface_forms, key=len, reverse=True):
            b = strip_zero_width(base)
            b_low = b.casefold()
            if low.startswith(b_low) and len(cleaned) > len(b):
                rest = cleaned[len(b) :].strip()
                if rest in e.valid_suffixes:
                    suffix_hits.append(e)
                    break
    if len(suffix_hits) == 1:
        e = suffix_hits[0]
        return MorphologyResult(cleaned, e.canonical_id, e.english, "valid_suffix", False, [])
    if len(suffix_hits) > 1:
        return MorphologyResult(
            cleaned, None, None, "ambiguous", False, [e.canonical_id for e in suffix_hits]
        )

    return MorphologyResult(cleaned, None, None, "unknown", False, [])
