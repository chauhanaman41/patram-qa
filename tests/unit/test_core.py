"""Comprehensive unit tests for contracts, coordinates, tables, charts, operators, language, search, gate, and presentation."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import fitz
import pytest
from evaluation.bootstrap import paired_family_bootstrap
from evaluation.score import (
    compute_anls,
    compute_brier_and_ece,
    compute_chartqa_relaxed,
    compute_retrieval_metrics,
    score_predictions,
)
from training.collate import build_assistant_only_labels
from training.promote import decide_adapter_promotion
from training.split import verify_no_family_leakage
from training.train import apply_qv_slice_mask, check_trainable_parameters

from patram_qa.contracts import (
    NormalizedBox,
    canonical_digest,
    decimal_to_canonical_str,
    serialize_missing_answer,
)
from patram_qa.evidence import (
    AxisCalibration,
    TableCellSpec,
    build_table_occupancy,
    calibrate_point,
    check_monotonic_trend,
    check_threshold_interval,
    parse_numeric_value,
)
from patram_qa.ingest import (
    crop_point_to_page,
    normalize_box_to_pixels,
    pixels_to_normalized_box,
)
from patram_qa.presentation import (
    derive_boxplot,
    derive_cdf,
    derive_decision_matrix,
    derive_dendrogram,
    derive_dumbbell,
    derive_funnel,
    derive_histogram,
    derive_kde,
    derive_pareto,
    derive_pearson_matrix,
    derive_pivot,
    derive_qq,
    derive_quadrant,
    derive_spc,
    derive_waffle,
    derive_waterfall,
    sanitize_csv_cell,
    sanitize_svg,
)
from patram_qa.readers.patram import (
    PatramClientConfig,
    PatramReader,
    build_patram_messages,
    estimate_image_tokens,
)
from patram_qa.reasoning import (
    apply_operator,
    compute_clause_diff,
    compute_dense_ranks,
    compute_growth_pct,
    compute_weighted_mean,
    convert_compatible_unit,
    wilson_upper_bound,
)


def test_canonical_digest_and_decimal() -> None:
    assert decimal_to_canonical_str(Decimal("58.00")) == "58"
    assert decimal_to_canonical_str(Decimal("-0.00")) == "0"
    assert canonical_digest({"b": 1, "a": 2}) == canonical_digest({"a": 2, "b": 1})
    assert serialize_missing_answer() == {"answer": "not found", "citations": []}


def test_coordinate_roundtrip_all_rotations() -> None:
    for rot in (0, 90, 180, 270):
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        page.set_rotation(rot)
        page.insert_text((72, 100), "Punjab 58", fontsize=12)
        pix = page.get_pixmap(dpi=120)
        box = NormalizedBox(x0=0.1, y0=0.2, x1=0.8, y1=0.45)
        px = normalize_box_to_pixels(box, pix.width, pix.height)
        back = pixels_to_normalized_box(px, pix.width, pix.height)
        px2 = normalize_box_to_pixels(back, pix.width, pix.height)
        for a, b in zip(px, px2):
            assert abs(a - b) <= 2
        doc.close()


def test_crop_point_mapping_unpadded_and_letterboxed() -> None:
    u, v = crop_point_to_page(
        0.5,
        0.5,
        left_px=100,
        top_px=200,
        crop_width_px=200,
        crop_height_px=100,
        page_width_px=1000,
        page_height_px=1000,
    )
    assert abs(u - 0.2) < 1e-6
    assert abs(v - 0.25) < 1e-6


def test_numeric_parsing_indian_and_missing_distinction() -> None:
    v1 = parse_numeric_value("₹1,25,000")
    assert v1.decimal_string == "125000" and v1.currency == "INR"
    v2 = parse_numeric_value("(42.5)")
    assert v2.decimal_string == "-42.5"
    v3 = parse_numeric_value("—")
    assert v3.kind.value == "missing" and v3.decimal_string is None
    v4 = parse_numeric_value("—", legend_defines_dash_as_zero=True)
    assert v4.decimal_string == "0"
    v5 = parse_numeric_value("2 percentage points")
    assert v5.kind.value == "percentage_points"


def test_table_occupancy_rejects_overlap() -> None:
    tid = uuid4()
    with pytest.raises(ValueError, match="Overlapping"):
        build_table_occupancy(
            tid,
            "Overlap",
            [
                TableCellSpec(row0=0, col0=0, raw_value="A", colspan=2, is_header=True),
                TableCellSpec(row0=0, col0=1, raw_value="B", is_header=True),
            ],
        )


def test_chart_calibration_and_intervals() -> None:
    axis = AxisCalibration(
        "y", "linear", tick1_pos=100, tick1_val=10, tick2_pos=300, tick2_val=30, check_pos=200, check_val=20
    )
    pt = calibrate_point(200, axis, mark_thickness_px=4.0)
    assert pt.exactness.value == "estimated"
    assert pt.low is not None and pt.high is not None and pt.low < Decimal("20") < pt.high
    ok18, _ = check_threshold_interval(Decimal("19.5"), Decimal("20.5"), ">", Decimal("18"))
    ok20, _ = check_threshold_interval(Decimal("19.5"), Decimal("20.5"), ">", Decimal("20"))
    ok_exact, _ = check_threshold_interval(Decimal("19.5"), Decimal("20.5"), "==", Decimal("20"))
    assert ok18 is True and ok20 is False and ok_exact is False
    ok_tr, _ = check_monotonic_trend(
        [(Decimal("10"), Decimal("11")), (Decimal("12"), Decimal("13"))], "increasing"
    )
    bad_tr, _ = check_monotonic_trend(
        [(Decimal("10"), Decimal("13")), (Decimal("12"), Decimal("14"))], "increasing"
    )
    assert ok_tr is True and bad_tr is False


def test_operators_units_and_diff() -> None:
    diff = apply_operator(
        "difference", [Decimal("42"), Decimal("58")], operand_ids=["v1", "v2"], unit="INR crore"
    )
    assert diff.value == "16"
    g = apply_operator("growth", [Decimal("42"), Decimal("58")], round_dp=2)
    assert g.value == "38.10"
    g0, w0 = compute_growth_pct(Decimal("0"), Decimal("10"))
    assert g0 is None and w0
    assert compute_weighted_mean([Decimal("80"), Decimal("50")], [Decimal("0.6"), Decimal("0.4")]) == Decimal(
        "68"
    )
    ranks = compute_dense_ranks([("a", Decimal("9")), ("b", Decimal("9")), ("c", Decimal("7"))])
    assert [r["rank"] for r in ranks] == [1, 1, 2]
    val, _ = convert_compatible_unit(Decimal("1"), "INR crore", "INR lakh")
    assert val == Decimal("100")
    with pytest.raises(ValueError, match="Incompatible"):
        convert_compatible_unit(Decimal("10"), "INR crore", "USD million")
    cl_diff = compute_clause_diff(
        [{"id": "c1", "text": "hello world"}, {"id": "c2", "text": "moved clause"}],
        [{"id": "c2", "text": "moved clause"}, {"id": "c1", "text": "hello brave world"}],
    )
    by_id = {d["clause_id"]: d["change"] for d in cl_diff}
    assert by_id["c2"] == "moved" and by_id["c1"] == "moved_and_edited"


def test_patram_adapter_contracts_and_qv_lora_mask() -> None:
    msgs = build_patram_messages("Extract JSON", 2, {"page": 1})
    assert len(msgs) == 1 and msgs[0]["role"] == "user"
    assert sum(1 for c in msgs[0]["content"] if c["type"] == "image") == 2
    assert estimate_image_tokens(1200, 1600) > 196
    reader = PatramReader(PatramClientConfig(model_root="var/models/patram1.5-7b"))
    with pytest.raises(ValueError, match="exceed"):
        reader.check_token_budget(30000, 4096)

    import numpy as np

    mat = np.ones((12288, 16), dtype=np.float32)
    masked = apply_qv_slice_mask(mat, 4096, 8192)
    assert float(masked[:4096].sum()) > 0
    assert float(masked[4096:8192].sum()) == 0
    assert float(masked[8192:].sum()) > 0
    ids, labels = build_assistant_only_labels([1, 2, 3], [4, 5], eos_id=100257)
    assert labels == [-100, -100, -100, 4, 5, 100257]


def test_visualization_math_derivations_and_exports() -> None:
    assert (
        derive_pivot(
            [{"d": "A", "q": "1", "v": 2}, {"d": "A", "q": "2", "v": 3}, {"d": "B", "q": "1", "v": 4}],
            "d",
            "q",
            "v",
        )["grand_total"]
        == 9.0
    )
    assert (
        derive_decision_matrix([{"option": "X", "scores": {"a": 80, "b": 50}}], {"a": 0.6, "b": 0.4})[
            "ranked"
        ][0]["total"]
        == 68.0
    )
    assert (
        derive_dumbbell(
            [{"e": "P", "p": 2024, "v": 10}, {"e": "P", "p": 2025, "v": 7}], "e", "p", "v", 2024, 2025
        )["pairs"][0]["delta"]
        == -3.0
    )
    assert [c["count"] for c in derive_waffle([("A", 1), ("B", 1), ("C", 1)])["cells"]] == [34, 33, 33]
    wf = derive_waterfall(100, [("Up", 20), ("Down", -5)], stated_closing=114)
    assert wf["computed_closing"] == 115.0 and wf["has_discrepancy"] is True
    fn = derive_funnel([("S1", 100), ("S2", 80), ("S3", 40)])
    assert fn["stages"][1]["step_conversion_pct"] == 80.0 and fn["stages"][2]["step_conversion_pct"] == 50.0
    assert len(derive_histogram([5, 5, 5, 5])["bins"]) == 1
    assert derive_boxplot([1, 2, 3, 4, 100])["outliers"] == [100.0]
    assert abs(derive_kde([float(i) for i in range(25)])["area"] - 1.0) < 0.02
    assert derive_cdf([1, 2, 2, 4])[1]["cdf"] == 0.75
    assert len(derive_qq([float(i) for i in range(12)])["points"]) == 12
    pm = derive_pearson_matrix([{"a": 1, "b": -1}, {"a": 2, "b": -2}, {"a": 3, "b": -3}], ["a", "b"])
    assert pm["matrix"]["a"]["b"] == -1.0
    assert set(
        [
            derive_dendrogram([("a", [0]), ("b", [1]), ("c", [10])])["merges"][0]["left"],
            derive_dendrogram([("a", [0]), ("b", [1]), ("c", [10])])["merges"][0]["right"],
        ]
    ) == {"a", "b"}
    assert derive_spc([10 + (i % 3) * 0.5 for i in range(25)])["ucl"] > 10
    assert derive_pareto([("A", 50), ("B", 30), ("C", 20)])["crossing_index"] == 1
    assert derive_quadrant([{"x": 50, "y": 50}], "x", "y", 50, 50)[0]["quadrant"] == "high_high"
    assert sanitize_csv_cell("=SUM(A1)") == "'=SUM(A1)"
    assert "<script" not in sanitize_svg("<svg><script>alert(1)</script><circle/></svg>")


def test_evaluation_metrics_and_bootstrap() -> None:
    assert compute_anls("Punjab", ["punjab"]) == 1.0
    assert compute_chartqa_relaxed("104", "100") is True
    assert compute_chartqa_relaxed("110", "100") is False
    rm = compute_retrieval_metrics(["x", "a", "b"], {"a", "b"})
    assert rm["support_at_5"] == 1.0 and rm["support_at_1"] == 0.0 and rm["mrr"] == 0.5
    be = compute_brier_and_ece([0.9, 0.1], [1, 0])
    assert be["brier"] < 0.02
    assert wilson_upper_bound(0, 300) < 0.02
    sc = score_predictions(
        [
            {
                "answerability": "absent",
                "prediction_status": "not_found",
                "raw_payload": {"answer": "not found", "citations": []},
            },
            {"answerability": "absent", "prediction_status": "system_error", "raw_payload": {}},
        ]
    )
    assert sc["system_errors"] == 1 and sc["exact_missing_contract_rate"] == 0.5
    bs = paired_family_bootstrap(
        [{"family_id": f"f{i}", "arm_a_correct": 0, "arm_b_correct": 1} for i in range(20)], n_resamples=500
    )
    assert bs["delta"] == 1.0 and bs["ci_low"] == 1.0
    assert (
        decide_adapter_promotion(
            paired_ci_lower=0.02,
            frozen_false_answer_rate=0.02,
            tuned_false_answer_rate=0.02,
            max_language_regression_pp=0.5,
        ).promote
        is True
    )
    assert (
        decide_adapter_promotion(
            paired_ci_lower=-0.01,
            frozen_false_answer_rate=0.02,
            tuned_false_answer_rate=0.02,
            max_language_regression_pp=0.0,
        ).promote
        is False
    )
    ok_split, _ = verify_no_family_leakage(
        [
            {"family_id": "f1", "split": "train", "image_digests": ["a"]},
            {"family_id": "f1", "split": "test", "image_digests": ["b"]},
        ]
    )
    assert ok_split is False
    assert (
        check_trainable_parameters([("vision_tower.fc1", type("P", (), {"requires_grad": True})())])["ok"]
        is False
    )
