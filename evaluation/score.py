"""Hand-verifiable evaluation metrics: supported accuracy, ANLS, ChartQA relaxed, retrieval, Brier, ECE."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from patram_qa.contracts.answer import MISSING_ANSWER_TEXT
from patram_qa.reasoning.gate import wilson_upper_bound


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            cur.append(min(cur[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def compute_anls(prediction: str, references: list[str], threshold: float = 0.5) -> float:
    """Official DocVQA Average Normalized Levenshtein Similarity."""
    p = " ".join(prediction.strip().casefold().split())
    if not references:
        return 0.0
    best = 0.0
    for ref in references:
        r = " ".join(ref.strip().casefold().split())
        denom = max(len(p), len(r))
        nl = (_levenshtein(p, r) / denom) if denom > 0 else 0.0
        sim = 1.0 - nl
        if sim >= threshold:
            best = max(best, sim)
    return round(best, 6)


def compute_chartqa_relaxed(prediction: str, reference: str, tol: float = 0.05) -> bool:
    """Official ChartQA relaxed accuracy (±5% numeric tolerance, exact normalized string otherwise)."""
    p = prediction.strip().rstrip("%").replace(",", "")
    r = reference.strip().rstrip("%").replace(",", "")
    try:
        pv, rv = float(p), float(r)
        if rv == 0.0:
            return abs(pv) < 1e-9
        return abs(pv - rv) / abs(rv) <= tol
    except ValueError:
        return p.casefold() == r.casefold()


def compute_retrieval_metrics(ranked_ids: list[str], gold_set: set[str]) -> dict[str, float]:
    """Complete support@1/5/10, MRR, and binary nDCG."""
    if not gold_set:
        return {"support_at_1": 0.0, "support_at_5": 0.0, "support_at_10": 0.0, "mrr": 0.0, "ndcg": 0.0}
    s1 = 1.0 if gold_set.issubset(set(ranked_ids[:1])) else 0.0
    s5 = 1.0 if gold_set.issubset(set(ranked_ids[:5])) else 0.0
    s10 = 1.0 if gold_set.issubset(set(ranked_ids[:10])) else 0.0
    mrr = 0.0
    dcg = 0.0
    for rank, cid in enumerate(ranked_ids, start=1):
        if cid in gold_set:
            if mrr == 0.0:
                mrr = 1.0 / rank
            dcg += 1.0 / math.log2(rank + 1)
    idcg = sum(1.0 / math.log2(r + 1) for r in range(1, len(gold_set) + 1))
    ndcg = (dcg / idcg) if idcg > 0 else 0.0
    return {
        "support_at_1": s1,
        "support_at_5": s5,
        "support_at_10": s10,
        "mrr": round(mrr, 6),
        "ndcg": round(ndcg, 6),
    }


def compute_brier_and_ece(probs: list[float], labels: list[int], bins: int = 10) -> dict[str, float]:
    if not probs or len(probs) != len(labels):
        return {"brier": 0.0, "ece": 0.0}
    n = len(probs)
    brier = sum((p - y) ** 2 for p, y in zip(probs, labels)) / n
    ordered = sorted(zip(probs, labels), key=lambda x: x[0])
    ece = 0.0
    for b in range(bins):
        lo = (b * n) // bins
        hi = ((b + 1) * n) // bins
        if hi <= lo:
            continue
        slice_items = ordered[lo:hi]
        avg_p = sum(p for p, _ in slice_items) / len(slice_items)
        avg_y = sum(y for _, y in slice_items) / len(slice_items)
        ece += (len(slice_items) / n) * abs(avg_p - avg_y)
    return {"brier": round(brier, 6), "ece": round(ece, 6)}


def score_predictions(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Score predictions against isolated gold records without counting system errors as abstentions."""
    ans_total = 0
    ans_supported = 0
    abs_total = 0
    abs_false_answers = 0
    abs_exact_missing = 0
    sys_errors = 0

    for it in items:
        status = it.get("prediction_status", "")
        if status == "system_error":
            sys_errors += 1
            if it.get("answerability") == "answerable":
                ans_total += 1
            else:
                abs_total += 1
            continue
        if it.get("answerability") == "answerable":
            ans_total += 1
            ok_val = _check_answer_match(it.get("predicted_answer", ""), it.get("gold_answers", []))
            ok_qual = set(it.get("required_qualifiers", [])).issubset(set(it.get("predicted_qualifiers", [])))
            ok_cite = bool(it.get("citations_resolved")) and len(it.get("predicted_citations", [])) > 0
            ok_extra = not bool(it.get("has_unsupported_claim"))
            if ok_val and ok_qual and ok_cite and ok_extra:
                ans_supported += 1
        elif it.get("answerability") == "absent":
            abs_total += 1
            pred_obj = it.get("raw_payload", {})
            is_exact_missing = pred_obj == {"answer": MISSING_ANSWER_TEXT, "citations": []}
            if is_exact_missing:
                abs_exact_missing += 1
            else:
                abs_false_answers += 1

    return {
        "answerable_total": ans_total,
        "supported_correct": ans_supported,
        "primary_supported_accuracy": round(ans_supported / ans_total, 6) if ans_total else None,
        "absent_total": abs_total,
        "false_answers": abs_false_answers,
        "false_answer_rate": round(abs_false_answers / abs_total, 6) if abs_total else None,
        "exact_missing_contract_rate": round(abs_exact_missing / abs_total, 6) if abs_total else None,
        "wilson_95_upper_false_answer": round(wilson_upper_bound(abs_false_answers, abs_total), 6)
        if abs_total
        else None,
        "system_errors": sys_errors,
    }


def _check_answer_match(pred: str, golds: list[str]) -> bool:
    p = pred.strip().casefold()
    if p == MISSING_ANSWER_TEXT:
        return False
    for g in golds:
        gn = g.strip().casefold()
        if p == gn:
            return True
        try:
            if Decimal(p.replace(",", "")) == Decimal(gn.replace(",", "")):
                return True
        except Exception:
            pass
    return False
