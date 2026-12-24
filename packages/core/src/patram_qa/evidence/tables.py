"""Table occupancy matrix, header-path expansion, Indian numeric parsing, continuation, and totals."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from patram_qa.contracts.common import NormalizedBox, decimal_to_canonical_str, new_uuid
from patram_qa.contracts.evidence import Cell, PointExactness, Value, ValueKind

_INDIC_DIGITS = str.maketrans(
    "०१२३४५६७८९০১২৩৪৫৬৭৮৯௦௧௨௩௪௫௬௭௮௯౦౧౨౩౪౫౬౭౮౯",
    "0123456789012345678901234567890123456789",
)
_MISSING_MARKERS = {"", "—", "–", "-", "n/a", "na", "nil*", "not available", "n.a.", "..."}
_CURRENCY_SYMBOLS = {
    "₹": "INR",
    "rs.": "INR",
    "rs": "INR",
    "inr": "INR",
    "$": "USD",
    "usd": "USD",
    "€": "EUR",
    "eur": "EUR",
    "£": "GBP",
    "gbp": "GBP",
}
_SUBTOTAL_RE = re.compile(r"\b(total|subtotal|sub-total|grand total)\b", re.IGNORECASE)
_RANGE_RE = re.compile(r"^\s*(-?\d[\d,\.]*)\s*(?:–|-|to)\s*(-?\d[\d,\.]*)\s*$", re.IGNORECASE)
_INEQ_RE = re.compile(
    r"^\s*(<=|>=|<|>|≤|≥|at least|at most|over|under|above|below)\s*₹?\s*(-?\d[\d,\.]*)\s*$", re.IGNORECASE
)
_SCALE_WORDS = {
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


def parse_numeric_value(
    raw_string: str,
    *,
    default_currency: str | None = None,
    default_unit: str | None = None,
    default_multiplier: Decimal = Decimal("1"),
    legend_defines_dash_as_zero: bool = False,
) -> Value:
    """Parse Indian grouping, parentheses negatives, currencies, ranges, inequalities, percents, and missing markers."""
    raw = raw_string
    cleaned = raw_string.translate(_INDIC_DIGITS).strip()
    low_clean = cleaned.casefold()

    if low_clean in _MISSING_MARKERS:
        if legend_defines_dash_as_zero and low_clean in {"—", "–", "-"}:
            return Value(
                kind=ValueKind.NUMBER,
                raw_string=raw,
                decimal_string="0",
                currency=default_currency,
                unit=default_unit,
                multiplier=decimal_to_canonical_str(default_multiplier),
            )
        return Value(
            kind=ValueKind.MISSING,
            raw_string=raw,
            missing_reason="dash_or_blank",
            currency=default_currency,
            unit=default_unit,
            multiplier=decimal_to_canonical_str(default_multiplier),
        )

    if low_clean in {"[redacted]", "redacted"}:
        return Value(kind=ValueKind.MISSING, raw_string=raw, missing_reason="redacted")
    if low_clean in {"n/ap", "inapplicable", "not applicable"}:
        return Value(kind=ValueKind.MISSING, raw_string=raw, missing_reason="inapplicable")
    if low_clean in {"illegible", "[illegible]"}:
        return Value(
            kind=ValueKind.MISSING,
            raw_string=raw,
            missing_reason="illegible",
            exactness=PointExactness.UNREADABLE,
        )

    is_negative = False
    work = cleaned
    if work.startswith("(") and work.endswith(")"):
        is_negative = True
        work = work[1:-1].strip()

    currency = default_currency
    for sym, code in sorted(_CURRENCY_SYMBOLS.items(), key=lambda kv: -len(kv[0])):
        if work.casefold().startswith(sym):
            currency = code
            work = work[len(sym) :].strip()
            break

    kind = ValueKind.CURRENCY if currency else ValueKind.NUMBER
    unit = default_unit
    multiplier = default_multiplier

    if work.casefold().endswith("percentage points") or work.casefold().endswith("pp"):
        kind = ValueKind.PERCENTAGE_POINTS
        unit = "percentage points"
        work = re.sub(r"\s*(percentage points|pp)$", "", work, flags=re.IGNORECASE).strip()
    elif work.endswith("%"):
        kind = ValueKind.PERCENT
        unit = "%"
        work = work[:-1].strip()

    for word, mult in _SCALE_WORDS.items():
        m = re.search(rf"\s+{word}\b", work, flags=re.IGNORECASE)
        if m:
            multiplier = mult
            work = (work[: m.start()] + work[m.end() :]).strip()
            if unit and word not in unit.casefold():
                unit = f"{unit} {word}"
            elif not unit:
                unit = f"{currency} {word}" if currency else word
            break

    m_ineq = _INEQ_RE.match(work)
    if m_ineq:
        num_str = m_ineq.group(2).replace(",", "")
        try:
            d = Decimal(num_str)
            if is_negative:
                d = -d
            return Value(
                kind=ValueKind.INEQUALITY,
                raw_string=raw,
                decimal_string=decimal_to_canonical_str(d),
                currency=currency,
                unit=unit,
                multiplier=decimal_to_canonical_str(multiplier),
            )
        except InvalidOperation:
            pass

    m_rng = _RANGE_RE.match(work)
    if m_rng and not work.startswith("-"):
        try:
            lo = Decimal(m_rng.group(1).replace(",", ""))
            hi = Decimal(m_rng.group(2).replace(",", ""))
            return Value(
                kind=ValueKind.RANGE,
                raw_string=raw,
                low_decimal=decimal_to_canonical_str(lo),
                high_decimal=decimal_to_canonical_str(hi),
                currency=currency,
                unit=unit,
                multiplier=decimal_to_canonical_str(multiplier),
            )
        except InvalidOperation:
            pass

    num_candidate = work.replace(",", "").replace(" ", "")
    if re.match(r"^[+-]?\d+(?:\.\d+)?$", num_candidate):
        d = Decimal(num_candidate)
        if is_negative:
            d = -abs(d)
        precision = len(num_candidate.split(".")[1]) if "." in num_candidate else 0
        return Value(
            kind=kind,
            raw_string=raw,
            decimal_string=decimal_to_canonical_str(d),
            currency=currency,
            unit=unit,
            multiplier=decimal_to_canonical_str(multiplier),
            precision=precision,
        )

    return Value(kind=ValueKind.TEXT, raw_string=raw, currency=currency, unit=unit)


def resolve_unit_and_scale(
    *,
    cell_unit: str | None = None,
    column_unit: str | None = None,
    row_unit: str | None = None,
    table_title_unit: str | None = None,
    section_unit: str | None = None,
    document_default_unit: str | None = None,
) -> tuple[str | None, list[str]]:
    """Precedence: cell -> column -> row -> table title -> section -> document default; flag contradictions."""
    ordered = [
        ("cell", cell_unit),
        ("column", column_unit),
        ("row", row_unit),
        ("table_title", table_title_unit),
        ("section", section_unit),
        ("document_default", document_default_unit),
    ]
    present = [(src, val) for src, val in ordered if val]
    if not present:
        return None, []
    distinct = {val.strip().casefold() for _, val in present}
    warnings: list[str] = []
    if len(distinct) > 1:
        warnings.append(f"unit_conflict:{','.join(f'{s}={v}' for s, v in present)}")
    return present[0][1], warnings


@dataclass
class TableCellSpec:
    row0: int
    col0: int
    raw_value: str
    rowspan: int = 1
    colspan: int = 1
    is_header: bool = False
    is_subtotal: bool | None = None
    box: NormalizedBox = field(default_factory=lambda: NormalizedBox(x0=0.0, y0=0.0, x1=1.0, y1=1.0))
    unit_hint: str | None = None
    nested_region_id: UUID | None = None
    note_region_ids: list[UUID] = field(default_factory=list)
    id: UUID = field(default_factory=new_uuid)


@dataclass
class ParsedTable:
    table_region_id: UUID
    title: str
    num_rows: int
    num_cols: int
    cells: list[Cell]
    values: dict[str, Value]
    occupancy: dict[tuple[int, int], UUID]
    header_paths: dict[str, list[str]]
    unit: str | None
    warnings: list[str] = field(default_factory=list)


def build_table_occupancy(
    table_region_id: UUID,
    title: str,
    specs: list[TableCellSpec],
    *,
    table_unit: str | None = None,
    currency: str | None = None,
) -> ParsedTable:
    """Construct validated occupancy matrix rejecting overlapping ownership and expanding parent header paths."""
    occupancy: dict[tuple[int, int], UUID] = {}
    cell_by_id: dict[UUID, TableCellSpec] = {}
    max_r = 0
    max_c = 0

    for spec in specs:
        if spec.row0 < 0 or spec.col0 < 0 or spec.rowspan < 1 or spec.colspan < 1:
            raise ValueError(
                f"Invalid cell origin/span: ({spec.row0},{spec.col0}) span=({spec.rowspan},{spec.colspan})"
            )
        for r in range(spec.row0, spec.row0 + spec.rowspan):
            for c in range(spec.col0, spec.col0 + spec.colspan):
                if (r, c) in occupancy:
                    raise ValueError(
                        f"Overlapping table cell occupancy at ({r}, {c}) in table {table_region_id}"
                    )
                occupancy[(r, c)] = spec.id
        cell_by_id[spec.id] = spec
        max_r = max(max_r, spec.row0 + spec.rowspan)
        max_c = max(max_c, spec.col0 + spec.colspan)

    # Identify header rows (top contiguous rows marked is_header) and column stub headers
    header_rows = sorted({s.row0 for s in specs if s.is_header})
    cells: list[Cell] = []
    values: dict[str, Value] = {}
    header_paths: dict[str, list[str]] = {}
    warnings: list[str] = []

    for spec in specs:
        path_ids: list[UUID] = []
        path_labels: list[str] = []
        if not spec.is_header:
            seen_h: set[UUID] = set()
            for hr in header_rows:
                if hr >= spec.row0:
                    continue
                hid = occupancy.get((hr, spec.col0))
                if hid and hid not in seen_h:
                    seen_h.add(hid)
                    path_ids.append(hid)
                    path_labels.append(cell_by_id[hid].raw_value.strip())
            if spec.col0 > 0:
                rid = occupancy.get((spec.row0, 0))
                if rid and rid != spec.id and rid not in seen_h:
                    seen_h.add(rid)
                    path_ids.append(rid)
                    path_labels.append(cell_by_id[rid].raw_value.strip())
        header_paths[str(spec.id)] = [lbl for lbl in path_labels if lbl]

        is_sub = spec.is_subtotal
        if is_sub is None and not spec.is_header:
            row_label = cell_by_id[occupancy[(spec.row0, 0)]].raw_value if (spec.row0, 0) in occupancy else ""
            is_sub = bool(_SUBTOTAL_RE.search(row_label))

        resolved_unit, unit_warns = resolve_unit_and_scale(
            cell_unit=spec.unit_hint,
            table_title_unit=table_unit,
        )
        warnings.extend(unit_warns)

        val = parse_numeric_value(
            spec.raw_value,
            default_currency=currency,
            default_unit=resolved_unit,
        )
        values[str(val.id)] = val
        cells.append(
            Cell(
                id=spec.id,
                table_region_id=table_region_id,
                row0=spec.row0,
                col0=spec.col0,
                rowspan=spec.rowspan,
                colspan=spec.colspan,
                is_header=spec.is_header,
                is_subtotal=bool(is_sub),
                header_path_ids=path_ids,
                nested_region_id=spec.nested_region_id,
                note_region_ids=spec.note_region_ids,
                raw_value=spec.raw_value,
                value_id=val.id,
                polygon=spec.box.to_polygon(),
            )
        )

    return ParsedTable(
        table_region_id=table_region_id,
        title=title,
        num_rows=max_r,
        num_cols=max_c,
        cells=cells,
        values=values,
        occupancy=occupancy,
        header_paths=header_paths,
        unit=table_unit,
        warnings=sorted(set(warnings)),
    )


def can_continue_table(
    prev_headers: list[str],
    next_headers: list[str],
    prev_unit: str | None,
    next_unit: str | None,
    prev_scope: str,
    next_scope: str,
    has_continuation_signal: bool,
) -> tuple[bool, str]:
    """Continue tables across pages only with compatible headers, units, scope, and continuation proof."""
    if not has_continuation_signal:
        return False, "missing_continuation_proof"
    norm_prev = [re.sub(r"\s+", " ", h.strip().casefold()) for h in prev_headers]
    norm_next = [re.sub(r"\s+", " ", h.strip().casefold()) for h in next_headers]
    if norm_prev != norm_next:
        return False, "incompatible_leaf_headers"
    if (prev_unit or "").strip().casefold() != (next_unit or "").strip().casefold():
        return False, "incompatible_units"
    if prev_scope.strip().casefold() != next_scope.strip().casefold():
        return False, "incompatible_scope"
    return True, "verified_continuation"


def verify_table_totals(
    component_values: list[Decimal],
    stated_total: Decimal,
    *,
    rounding_tolerance: Decimal = Decimal("0.01"),
) -> dict[str, Any]:
    computed = sum(component_values, Decimal("0"))
    diff = stated_total - computed
    return {
        "computed": decimal_to_canonical_str(computed),
        "stated": decimal_to_canonical_str(stated_total),
        "discrepancy": decimal_to_canonical_str(diff),
        "within_tolerance": abs(diff) <= rounding_tolerance,
    }
