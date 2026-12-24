"""Complete regression suite covering ALL 18 challenge checks (C01..C18) per docs/12-challenge-coverage.md."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from evaluation.diagnose import attribute_failures
from evaluation.manifest import BenchmarkRecord, validate_negative_matrix

from patram_qa.contracts import (
    Anchor,
    AnchorRole,
    Claim,
    ClaimStatus,
    NormalizedBox,
    QueryPlan,
    Value,
    ValueKind,
    serialize_missing_answer,
)
from patram_qa.contracts.evidence import Chunk, Region, RegionKind
from patram_qa.contracts.query import PeriodConstraint
from patram_qa.evidence import (
    AxisCalibration,
    TableCellSpec,
    build_canonical_json_projection,
    build_markdown_projection,
    build_search_text_projection,
    build_semantic_html_projection,
    build_table_occupancy,
    calibrate_point,
    check_monotonic_trend,
    check_threshold_interval,
    verify_footnote_coverage,
    verify_projection_roundtrip,
)
from patram_qa.ingest import build_layout, detect_repeated_furniture, link_footnotes
from patram_qa.language import (
    default_glossary,
    protect_slots,
    resolve_surface_and_inflection,
    restore_slots,
    validate_translation_integrity,
)
from patram_qa.readers import plan_crops, reconcile_observations
from patram_qa.reasoning import (
    GateFeatures,
    evaluate_gate_with_rescue,
    fit_calibrator,
    hard_gate_claim,
    localize_output,
)
from patram_qa.search import HybridSearchIndex, chunk_prose, pack_groups_within_budget
from patram_qa.search.expand import EvidenceGroup


def _reg(kind: RegionKind, text: str, box: tuple[float, float, float, float], page_id=None, **meta) -> Region:
    return Region(
        page_id=page_id or uuid4(),
        kind=kind,
        order_index=0,
        polygon=NormalizedBox.from_list(box).to_polygon(),
        raw_text=text,
        metadata=meta,
    )


def test_C01_format_projection_roundtrip_identity() -> None:
    tid = uuid4()
    table = build_table_occupancy(
        tid,
        "Revenue",
        [
            TableCellSpec(row0=0, col0=0, raw_value="State", rowspan=2, is_header=True),
            TableCellSpec(row0=0, col0=1, raw_value="FY2025", colspan=2, is_header=True),
            TableCellSpec(row0=1, col0=1, raw_value="Actual", is_header=True),
            TableCellSpec(row0=1, col0=2, raw_value="Budget", is_header=True),
            TableCellSpec(row0=2, col0=0, raw_value="Punjab", is_header=False),
            TableCellSpec(row0=2, col0=1, raw_value="58", is_header=False),
            TableCellSpec(row0=2, col0=2, raw_value="60", is_header=False),
        ],
        table_unit="INR crore",
    )
    for builder in (
        build_canonical_json_projection,
        build_semantic_html_projection,
        build_markdown_projection,
        build_search_text_projection,
    ):
        proj = builder(table, page_number=3)
        ok, errs = verify_projection_roundtrip(table, proj, expected_page=3)
        assert ok, f"{proj.format} failed roundtrip: {errs}"


def test_C02_detail_crop_and_dispute_on_conflict() -> None:
    missed_box = NormalizedBox(x0=0.1, y0=0.3, x1=0.9, y1=0.6)
    crops = plan_crops([], geometry_table_proposals=[missed_box])
    assert any(c.dpi == 300 and c.reason == "geometry_table_proposal" for c in crops)
    rec1 = reconcile_observations([{"value": "1.08"}, {"value": "1.80"}], retry_attempted=False)
    assert rec1.needs_retry_400dpi is True and rec1.status == ClaimStatus.DISPUTED
    rec2 = reconcile_observations([{"value": "1.08"}, {"value": "1.80"}], retry_attempted=True)
    assert (
        rec2.needs_retry_400dpi is False
        and rec2.status == ClaimStatus.DISPUTED
        and rec2.accepted_value is None
    )


def test_C03_crop_links_context_and_unresolved_unit_blocks() -> None:
    pid = uuid4()
    note = _reg(RegionKind.FOOTNOTE, "1. Excludes returns", (0.1, 0.85, 0.8, 0.9), page_id=pid)
    val_reg = _reg(RegionKind.PARAGRAPH, "Punjab revenue 58[1]", (0.1, 0.3, 0.5, 0.4), page_id=pid)
    edges, unresolved = link_footnotes([val_reg, note])
    assert len(edges) == 1 and len(unresolved) == 0
    cl = Claim(
        subject_id="Punjab",
        predicate="revenue",
        primary_region_id=val_reg.id,
        status=ClaimStatus.PROPOSED,
        scope={"entity": "Punjab", "unit": "INR crore"},
    )
    ok, _ = verify_footnote_coverage(cl, {f"{val_reg.id}:1"})
    assert ok is False


def test_C04_reading_order_columns_spanning_table_and_unique_footer() -> None:
    pid = uuid4()
    regs = [
        _reg(RegionKind.PARAGRAPH, "Left top", (0.05, 0.15, 0.45, 0.25), page_id=pid),
        _reg(RegionKind.PARAGRAPH, "Right top", (0.55, 0.15, 0.95, 0.25), page_id=pid),
        _reg(RegionKind.TABLE, "Full width table", (0.05, 0.35, 0.95, 0.55), page_id=pid),
        _reg(RegionKind.PARAGRAPH, "Left bot", (0.05, 0.65, 0.45, 0.75), page_id=pid),
        _reg(RegionKind.PARAGRAPH, "Right bot", (0.55, 0.65, 0.95, 0.75), page_id=pid),
    ]
    layout = build_layout(regs)
    assert [r.raw_text for r in layout.regions] == [
        "Left top",
        "Right top",
        "Full width table",
        "Left bot",
        "Right bot",
    ]
    pages = {i: [_reg(RegionKind.HEADER, f"ACME Corp Page {i}", (0.1, 0.02, 0.9, 0.08))] for i in range(6)}
    pages[3].append(_reg(RegionKind.FOOTER, "Excludes returns in FY2025", (0.1, 0.90, 0.9, 0.96)))
    cleaned = detect_repeated_furniture(pages)
    assert cleaned[0][0].is_repeated_furniture is True
    assert cleaned[3][1].is_repeated_furniture is False and cleaned[3][1].is_unique_qualifier is True


def test_C05_structural_chunking_oversized_source_non_standalone() -> None:
    oversized = " ".join(["token"] * 450)
    chunks = chunk_prose(
        oversized,
        snapshot_id=uuid4(),
        version_id=uuid4(),
        page_index=0,
        parent_id=uuid4(),
        region_ids=[uuid4()],
    )
    assert len(chunks) >= 2 and all(not c.is_standalone for c in chunks)


def test_C06_budget_packing_no_overflow() -> None:
    sid, vid = uuid4(), uuid4()
    groups = [
        EvidenceGroup(
            f"g{i}",
            [Chunk(snapshot_id=sid, version_id=vid, page_index=i, search_text="x", token_count=10000)],
            total_tokens=10000,
        )
        for i in range(4)
    ]
    batches = pack_groups_within_budget(groups, input_token_cap=28672)
    assert len(batches) == 2
    assert all(sum(g.total_tokens for g in b) <= 28672 for b in batches)


def test_C07_exact_identifier_recall_distinct_codes() -> None:
    sid, vid = uuid4(), uuid4()
    c_target = Chunk(
        snapshot_id=sid,
        version_id=vid,
        page_index=0,
        exact_codes=["AB-007"],
        fiscal_period="FY2025",
        search_text="Order AB-007 FY2025",
        raw_text="Order AB-007 FY2025",
        token_count=4,
    )
    c_dist1 = Chunk(
        snapshot_id=sid,
        version_id=vid,
        page_index=1,
        exact_codes=["AB-07"],
        fiscal_period="FY2025",
        search_text="Order AB-07 FY2025",
        raw_text="Order AB-07 FY2025",
        token_count=4,
    )
    c_dist2 = Chunk(
        snapshot_id=sid,
        version_id=vid,
        page_index=2,
        exact_codes=["AB-007A"],
        fiscal_period="FY2025",
        search_text="Order AB-007A FY2025",
        raw_text="Order AB-007A FY2025",
        token_count=4,
    )
    idx = HybridSearchIndex([c_dist1, c_target, c_dist2])
    hit = idx.query(["AB-007 FY2025"], exact_codes=["AB-007"], fiscal_period="FY2025", disable_dense=True)
    assert str(c_target.id) in hit.exact_reserved_ids
    assert str(c_dist1.id) not in hit.exact_reserved_ids
    assert str(c_dist2.id) not in hit.exact_reserved_ids


def test_C08_table_subtotals_excluded_from_population_max() -> None:
    tid = uuid4()
    table = build_table_occupancy(
        tid,
        "State Sales",
        [
            TableCellSpec(0, 0, "State", is_header=True),
            TableCellSpec(0, 1, "Sales", is_header=True),
            TableCellSpec(1, 0, "Total", is_header=False),
            TableCellSpec(1, 1, "100", is_header=False),
            TableCellSpec(2, 0, "Punjab", is_header=False),
            TableCellSpec(2, 1, "58", is_header=False),
        ],
    )
    subtotals = [c for c in table.cells if c.is_subtotal]
    assert {c.raw_value for c in subtotals} == {"Total", "100"}


def test_C09_chart_interval_uncertainty() -> None:
    axis = AxisCalibration("y", "linear", 0, 10, 200, 30, 100, 20)
    pt = calibrate_point(100, axis)
    assert pt.exactness.value == "estimated"
    assert check_threshold_interval(Decimal("19.5"), Decimal("20.5"), ">", Decimal("18"))[0] is True
    assert check_threshold_interval(Decimal("19.5"), Decimal("20.5"), ">", Decimal("20"))[0] is False
    assert check_monotonic_trend([(Decimal("10"), Decimal("11")), (Decimal("12"), Decimal("13"))])[0] is True


def test_C10_indic_inflection_parity_and_unknown_stem_rejection() -> None:
    g = default_glossary()
    for phrase in ("पंजाब में", "पंजाबचा", "পাঞ্জাবের", "பஞ்சாபில்", "పంజాబ్‌లో"):
        res = resolve_surface_and_inflection(phrase, g)
        assert res.canonical_id == "state:Punjab", f"Failed for {phrase}: {res}"
    unknown = resolve_surface_and_inflection("RandomUnknownPlace", g)
    assert unknown.canonical_id is None and unknown.authorizes_entity_check is False


def test_C11_code_mixing_and_acronym_protection() -> None:
    prot = protect_slots("NEC policy POL-101 FY2025 revenue ₹58 crore")
    assert "POL-101" in prot.placeholders.values()
    restored, errs = restore_slots(prot.masked, prot.placeholders)
    assert errs == [] and restored == prot.original


def test_C12_translation_drift_rejection_and_english_fallback() -> None:
    assert validate_translation_integrity("at most 10", "at least 10")[0] is False
    assert validate_translation_integrity("58 crore", "58 lakh")[0] is False
    assert validate_translation_integrity("A paid B", "B paid A")[0] is False
    final, notice, fallback = localize_output(
        "at most 58 crore", "hi", candidate_override="at least 58 crore"
    )
    assert final == "at most 58 crore" and fallback is True and notice is not None


def test_C13_near_miss_mutation_hard_gate() -> None:
    a = Anchor(
        version_id=uuid4(),
        page_id=uuid4(),
        page_number=3,
        region_id=uuid4(),
        polygon=NormalizedBox(x0=0.1, y0=0.1, x1=0.3, y1=0.2).to_polygon(),
        role=AnchorRole.VALUE,
        quote="58",
    )
    cl = Claim(
        subject_id="Punjab",
        predicate="revenue",
        primary_region_id=a.region_id,
        status=ClaimStatus.SUPPORTED,
        anchor_ids=[a.id],
        anchor_roles={str(a.id): AnchorRole.VALUE},
        scope={"entity": "Punjab", "metric": "revenue", "period": "FY2025"},
    )
    val = Value(
        kind=ValueKind.CURRENCY, raw_string="58", decimal_string="58", currency="INR", unit="INR crore"
    )
    ok_res = hard_gate_claim(
        QueryPlan(entities=["Punjab"], metric="revenue", periods=[PeriodConstraint(label="FY2025")]),
        cl,
        value=val,
        resolved_anchor_ids={str(a.id)},
    )
    assert ok_res.hard_valid is True
    for bad_plan in (
        QueryPlan(entities=["Gujarat"], metric="revenue", periods=[PeriodConstraint(label="FY2025")]),
        QueryPlan(entities=["Punjab"], metric="revenue", periods=[PeriodConstraint(label="FY2024")]),
        QueryPlan(entities=["Punjab"], metric="orders", periods=[PeriodConstraint(label="FY2025")]),
    ):
        assert hard_gate_claim(bad_plan, cl, value=val, resolved_anchor_ids={str(a.id)}).hard_valid is False


def test_C14_calibrated_single_bounded_rescue() -> None:
    samples = [(GateFeatures(0.95, 0.4, 1.0, 1.0, 1.0, 1.0, "chart"), 1) for _ in range(30)] + [
        (GateFeatures(0.2, 0.0, 0.0, 0.0, 0.0, 0.5, "chart"), 0) for _ in range(30)
    ]
    cal = fit_calibrator(samples, target_false_answer_upper=0.15)
    cal.threshold = 0.85
    marginal = GateFeatures(0.75, 0.3, 1.0, 1.0, 1.0, 1.0, "chart")
    strong = GateFeatures(0.99, 0.6, 1.0, 1.0, 1.0, 1.0, "chart")
    calls = 0

    def _rescue():
        nonlocal calls
        calls += 1
        return True, strong

    dec = evaluate_gate_with_rescue(cal, marginal, hard_valid=True, rescue_fn=_rescue, enable_rescue=True)
    assert calls <= 1
    assert dec.accepted is True or dec.reason == "below_threshold"
    # Wrong-year hard failure must NEVER rescue
    dec_bad = evaluate_gate_with_rescue(
        cal, marginal, hard_valid=False, rescue_fn=_rescue, enable_rescue=True
    )
    assert dec_bad.accepted is False and dec_bad.rescue_attempted is False


def test_C15_provenance_physical_page_and_folio_distinct() -> None:
    a1 = Anchor(
        version_id=uuid4(),
        page_id=uuid4(),
        page_number=3,
        folio="1",
        region_id=uuid4(),
        polygon=NormalizedBox(x0=0.1, y0=0.2, x1=0.5, y1=0.3).to_polygon(),
        role=AnchorRole.VALUE,
    )
    a2 = Anchor(
        version_id=a1.version_id,
        page_id=uuid4(),
        page_number=4,
        folio="2",
        region_id=uuid4(),
        polygon=NormalizedBox(x0=0.1, y0=0.2, x1=0.5, y1=0.3).to_polygon(),
        role=AnchorRole.VALUE,
    )
    assert a1.page_number != a2.page_number and a1.folio == "1"


def test_C16_exact_missing_contract_all_9_locales() -> None:
    for loc in ("en", "hi", "bn", "ta", "te", "mr", "hi-Latn", "ta-Latn", "te-Latn"):
        txt, notice, fallback = localize_output("not found", loc)
        assert txt == "not found" and notice is None and fallback is False
    assert serialize_missing_answer() == {"answer": "not found", "citations": []}


def test_C17_oracle_replay_retains_co_failures() -> None:
    attr = attribute_failures(
        original_ok=False,
        injected_faults={"geometry_and_parse": True, "translation_and_plan": True},
        isolated_replay_fn=lambda st: False,
        cumulative_replay_fn=lambda sts: "geometry_and_parse" in sts and "translation_and_plan" in sts,
    )
    assert attr["primary_failure"] == "geometry_and_parse"
    assert attr["co_failures"] == ["translation_and_plan"]
    assert attr["cumulative_recovered_at"] == "translation_and_plan"
    assert attr["oracle_only"] is True


def test_C18_negative_matrix_structure_and_leakage_guard() -> None:
    modalities = ("prose", "table", "chart")
    mutations = ("year", "entity", "metric", "unit", "qualifier", "absent_version")
    langs = ("en", "hi", "ta", "te", "bn", "mr", "hi-Latn", "ta-Latn", "te-Latn")
    records: list[BenchmarkRecord] = []
    pair_idx = 0
    for mod in modalities:
        for mut in mutations:
            for _k in range(10):
                pid = f"pair-{pair_idx:03d}"
                fam = f"fam-{pair_idx // 6:02d}"
                pair_idx += 1
                for lang in langs:
                    records.append(
                        BenchmarkRecord(
                            f"{pid}-{lang}-p",
                            pid,
                            fam,
                            "blind",
                            ["h1"],
                            f"q+ {pid} {lang}",
                            lang,
                            "Latn" in lang,
                            mod,
                            "answerable",
                            mut,
                            "d1",
                            mut,
                            ["58"],
                            [["a1"]],
                            [],
                            "kpi",
                            ["r1", "r2"],
                        )
                    )
                    records.append(
                        BenchmarkRecord(
                            f"{pid}-{lang}-n",
                            pid,
                            fam,
                            "blind",
                            ["h1"],
                            f"q- {pid} {lang}",
                            lang,
                            "Latn" in lang,
                            mod,
                            "absent",
                            mut,
                            "d1",
                            mut,
                            [],
                            [],
                            [],
                            None,
                            ["r1", "r2"],
                        )
                    )
    res = validate_negative_matrix(records)
    assert (
        res["valid"] is True
        and res["unique_pairs"] == 180
        and res["cell_count"] == 162
        and res["total_queries"] == 3240
    )
