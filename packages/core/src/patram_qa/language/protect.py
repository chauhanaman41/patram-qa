"""Placeholder protection and translation integrity validation (numbers, codes, polarity, roles, units)."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

# Order matters: codes/quotes/fiscal labels/currencies/units before bare numbers.
_PROTECT_PATTERNS = [
    ("QUOTE", re.compile(r'"[^"]+"|\'[^\']+\'')),
    ("CODE", re.compile(r"\b[A-Z]{2,6}-\d+[A-Z0-9-]*\b")),
    ("FISCAL", re.compile(r"\bFY\s?\d{4}(?:[-/]\d{2,4})?\b", re.IGNORECASE)),
    (
        "CURRENCY_AMT",
        re.compile(
            r"(?:₹|INR|Rs\.?|USD|\$|EUR|€|GBP|£)\s?\d[\d,\.]*(?:\s*(?:crores?|lakhs?|thousands?|millions?|billions?))?",
            re.IGNORECASE,
        ),
    ),
    ("YEAR", re.compile(r"\b(?:19|20)\d{2}\b")),
    ("NUMBER", re.compile(r"[+-]?\d+(?:[,\.]\d+)*%?")),
    ("ACRONYM", re.compile(r"\b[A-Z]{2,}\b")),
]
_EXACT_CODE_RE = re.compile(r"\b[A-Za-z]{1,6}-\d+[A-Za-z0-9-]*\b")
_PLACEHOLDER_RE = re.compile(r"__SLOT_[A-Z_]+_\d+__")

_POLARITY_PAIRS = [
    (
        re.compile(r"\bat\s+least\b|>=|≥|कम से कम", re.IGNORECASE),
        re.compile(r"\bat\s+most\b|<=|≤|अधिक से अधिक", re.IGNORECASE),
    ),
    (
        re.compile(r"\bmore\s+than\b|\babove\b|\bgreater\s+than\b", re.IGNORECASE),
        re.compile(r"\bless\s+than\b|\bbelow\b|\bunder\b", re.IGNORECASE),
    ),
    (
        re.compile(r"\bexclud(?:e|es|ing|ed)\b", re.IGNORECASE),
        re.compile(r"\binclud(?:e|es|ing|ed)\b", re.IGNORECASE),
    ),
]
_NEGATION_RE = re.compile(
    r"\b(not|no|never|without|excluding|except|neither|nor|नहीं|बिना|இல்லை|లేదు|না|नाही)\b", re.IGNORECASE
)
_UNIT_RE = re.compile(
    r"\b(crores?|lakhs?|thousands?|millions?|billions?|percentage points?|%)\b", re.IGNORECASE
)
_PAY_ROLE_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]*)\s+paid\s+([A-Za-z][A-Za-z0-9_]*)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ProtectedText:
    original: str
    masked: str
    placeholders: dict[str, str] = field(default_factory=dict)


def extract_exact_codes(text: str) -> list[str]:
    """Extract case-sensitive, leading-zero-preserving identifier codes (e.g. AB-007 != AB-07 != AB-007A)."""
    seen: list[str] = []
    for m in _EXACT_CODE_RE.finditer(text):
        code = m.group(0)
        if code not in seen:
            seen.append(code)
    return seen


_PLACEHOLDER_TOKEN_RE = re.compile(r"__SLOT_[A-Z_]+_\d+__")


def protect_slots(text: str, extra_literals: list[str] | None = None) -> ProtectedText:
    """Replace protected literals with unique immutable placeholder tokens without nesting."""
    placeholders: dict[str, str] = {}
    masked = text
    idx = 0

    def _apply_outside_placeholders(src: str, pattern: re.Pattern[str], label: str) -> str:
        nonlocal idx
        out: list[str] = []
        pos = 0
        for pm in _PLACEHOLDER_TOKEN_RE.finditer(src):
            seg = src[pos : pm.start()]

            def _sub(match: re.Match[str], lbl: str = label) -> str:
                nonlocal idx
                token = f"__SLOT_{lbl}_{idx}__"
                idx += 1
                placeholders[token] = match.group(0)
                return token

            out.append(pattern.sub(_sub, seg))
            out.append(pm.group(0))
            pos = pm.end()
        tail = src[pos:]

        def _sub_tail(match: re.Match[str], lbl: str = label) -> str:
            nonlocal idx
            token = f"__SLOT_{lbl}_{idx}__"
            idx += 1
            placeholders[token] = match.group(0)
            return token

        out.append(pattern.sub(_sub_tail, tail))
        return "".join(out)

    for lit in sorted(set(extra_literals or []), key=len, reverse=True):
        if lit:
            masked = _apply_outside_placeholders(masked, re.compile(re.escape(lit)), "ALIAS")

    for label, pattern in _PROTECT_PATTERNS:
        masked = _apply_outside_placeholders(masked, pattern, label)

    return ProtectedText(original=text, masked=masked, placeholders=placeholders)


def restore_slots(masked: str, placeholders: dict[str, str]) -> tuple[str, list[str]]:
    """Verify exact placeholder multiset equality before restoring literals."""
    expected = Counter(placeholders.keys())
    found = Counter(_PLACEHOLDER_RE.findall(masked))
    errors: list[str] = []
    if expected != found:
        missing = sorted((expected - found).elements())
        extra = sorted((found - expected).elements())
        if missing:
            errors.append(f"missing_placeholders:{','.join(missing)}")
        if extra:
            errors.append(f"extra_or_duplicate_placeholders:{','.join(extra)}")
        return masked, errors
    out = masked
    for token, val in placeholders.items():
        out = out.replace(token, val)
    return out, []


def validate_translation_integrity(source_en: str, candidate: str) -> tuple[bool, list[str]]:
    """Check polarity, negation, inequalities, payer/recipient role order, and unit preservation (C12)."""
    errors: list[str] = []
    # Check polarity swaps (e.g. "at least" <-> "at most", "excluding" <-> "including")
    for pos_re, neg_re in _POLARITY_PAIRS:
        src_pos = bool(pos_re.search(source_en))
        src_neg = bool(neg_re.search(source_en))
        cand_pos = bool(pos_re.search(candidate))
        cand_neg = bool(neg_re.search(candidate))
        if src_pos and not src_neg and cand_neg and not cand_pos:
            errors.append(f"polarity_flip:{pos_re.pattern[:16]}->{neg_re.pattern[:16]}")
        if src_neg and not src_pos and cand_pos and not cand_neg:
            errors.append(f"polarity_flip:{neg_re.pattern[:16]}->{pos_re.pattern[:16]}")

    # Check unit preservation without conversion (e.g. crore -> lakh)
    src_units = {u.casefold().rstrip("s") for u in _UNIT_RE.findall(source_en)}
    cand_units = {u.casefold().rstrip("s") for u in _UNIT_RE.findall(candidate)}
    if src_units and cand_units and src_units != cand_units:
        errors.append(f"unit_drift:{sorted(src_units)}->{sorted(cand_units)}")

    # Check negation loss/inversion when comparing English-to-English or mixed rewrites
    if bool(_NEGATION_RE.search(source_en)) and not bool(_NEGATION_RE.search(candidate)):
        # Allow legitimate Indic equivalents checked by _NEGATION_RE; missing triggers error.
        errors.append("negation_dropped")

    # Check payer/recipient order swap
    src_role = _PAY_ROLE_RE.search(source_en)
    cand_role = _PAY_ROLE_RE.search(candidate)
    if src_role and cand_role:
        if (src_role.group(1).casefold(), src_role.group(2).casefold()) != (
            cand_role.group(1).casefold(),
            cand_role.group(2).casefold(),
        ):
            errors.append("operand_role_order_swapped")

    return len(errors) == 0, errors
