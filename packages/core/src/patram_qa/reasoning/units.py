"""Money/unit scaling and compatibility checks using exact Decimal precision 38."""

from __future__ import annotations

from decimal import Decimal, getcontext

getcontext().prec = 38

SCALE_MULTIPLIERS: dict[str, Decimal] = {
    "unit": Decimal("1"),
    "one": Decimal("1"),
    "thousand": Decimal("1000"),
    "thousands": Decimal("1000"),
    "lakh": Decimal("100000"),
    "lakhs": Decimal("100000"),
    "crore": Decimal("10000000"),
    "crores": Decimal("10000000"),
    "million": Decimal("1000000"),
    "millions": Decimal("1000000"),
    "billion": Decimal("1000000000"),
    "billions": Decimal("1000000000"),
}


def normalize_scale_multiplier(unit: str | None) -> tuple[str | None, Decimal]:
    """Extract currency/base label and exact Decimal scale multiplier (lakh=1e5, crore=1e7)."""
    if not unit:
        return None, Decimal("1")
    low = unit.strip().casefold()
    for word, mult in SCALE_MULTIPLIERS.items():
        if word in low.split():
            base = " ".join(tok for tok in unit.split() if tok.casefold() != word).strip() or None
            return base, mult
    return unit.strip(), Decimal("1")


def convert_compatible_unit(
    amount: Decimal,
    src_unit: str | None,
    dst_unit: str | None,
    *,
    fx_rates: dict[tuple[str, str], Decimal] | None = None,
) -> tuple[Decimal, str | None]:
    """Convert only compatible units; reject currency mismatches without an explicit cited FX rate."""
    if not dst_unit or (src_unit or "").casefold() == dst_unit.casefold():
        return amount, src_unit or dst_unit
    src_norm = (src_unit or "").strip().casefold()
    dst_norm = dst_unit.strip().casefold()
    if src_norm in {"%", "percent"} and dst_norm in {"percentage points", "pp"}:
        raise ValueError("Cannot convert percent directly to percentage points without difference semantics")
    if dst_norm in {"%", "percent"} and src_norm in {"percentage points", "pp"}:
        raise ValueError("Cannot convert percentage points to percent")

    src_base, src_mult = normalize_scale_multiplier(src_unit)
    dst_base, dst_mult = normalize_scale_multiplier(dst_unit)

    if (src_base or "").casefold() == (dst_base or "").casefold():
        return (amount * src_mult) / dst_mult, dst_unit

    if fx_rates and src_base and dst_base:
        key = (src_base.upper(), dst_base.upper())
        if key in fx_rates:
            return (amount * src_mult * fx_rates[key]) / dst_mult, dst_unit

    raise ValueError(f"Incompatible units '{src_unit}' -> '{dst_unit}' (no cited exchange rate)")
