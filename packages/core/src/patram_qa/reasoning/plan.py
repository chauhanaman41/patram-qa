"""Typed query planner (Qwen2.5-7B-Instruct adapter + deterministic rule/glossary planner)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import Any

from patram_qa.contracts.errors import ToolUnavailableError
from patram_qa.contracts.query import PeriodConstraint, QueryIntent, QueryPlan, SlotValue
from patram_qa.language.detect import detect_language
from patram_qa.language.glossary import ScopedGlossary, default_glossary
from patram_qa.language.morphology import resolve_surface_and_inflection
from patram_qa.language.normalize import normalize_query
from patram_qa.language.protect import extract_exact_codes, protect_slots

_YEAR_RE = re.compile(r"\b((?:FY\s?)?(?:19|20)\d{2}(?:[-/]\d{2,4})?)\b", re.IGNORECASE)
_VIEW_NUM_RE = re.compile(r"\bview\s*#?(\d{1,3})\b", re.IGNORECASE)
_THRESHOLD_RE = re.compile(
    r"\b(above|over|greater than|more than|at least|below|under|less than|at most)\s+(-?\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)
_UNIT_HINT_RE = re.compile(
    r"\b(INR\s+crore|INR\s+lakh|USD|crores?|lakhs?|thousands?|percentage points?|%)\b", re.IGNORECASE
)

_VIEW_PHRASE_HINTS = {
    "dumbbell": 17,
    "slopegraph": 19,
    "waterfall": 39,
    "funnel": 40,
    "waffle": 38,
    "pareto": 99,
    "decision matrix": 7,
    "weighted scoring": 7,
    "raci": 6,
    "redline": 9,
    "diff table": 9,
    "swimlane": 60,
    "bpmn": 61,
    "sankey": 62,
    "gantt": 87,
    "timeline": 88,
    "kwic": 93,
    "concordance": 93,
    "kpi": 95,
    "scorecard": 95,
    "horizontal bar": 12,
    "vertical bar": 11,
    "bar chart": 11,
    "line chart": 23,
    "pie chart": 33,
    "donut": 34,
    "scatter": 51,
    "treemap": 69,
    "sunburst": 70,
    "choropleth": 79,
    "candlestick": 29,
    "ohlc": 30,
    "histogram": 41,
    "box plot": 42,
    "violin": 43,
    "quadrant": 100,
    "spc": 98,
    "control chart": 98,
    "gauge": 96,
}


class QwenPlanner:
    """Adapter for Qwen/Qwen2.5-7B-Instruct local planner."""

    provider = "qwen2.5_7b_instruct"

    def __init__(self, model_dir: str = "var/models/planner") -> None:
        self.model_dir = model_dir

    @cached_property
    def components(self) -> tuple[Any, Any]:
        if not (Path(self.model_dir) / "config.json").exists():
            raise ToolUnavailableError("qwen_planner_unavailable", "Missing local planner weights")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        return (
            AutoTokenizer.from_pretrained(self.model_dir, local_files_only=True),
            AutoModelForCausalLM.from_pretrained(
                self.model_dir, local_files_only=True, dtype=torch.bfloat16, device_map="auto"
            ).eval(),
        )

    def plan(self, question: str) -> QueryPlan:
        import torch

        from patram_qa.readers.patram import extract_json_payload, load_prompt_template

        tokenizer, model = self.components
        prompt = load_prompt_template("plan") + "\nJSON schema:\n" + str(QueryPlan.model_json_schema())
        messages = [{"role": "system", "content": prompt}, {"role": "user", "content": question}]
        inputs = tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
        ).to(model.device)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=768, do_sample=False)
        decoded = tokenizer.decode(output[0, inputs.input_ids.shape[1] :], skip_special_tokens=True)
        payload = extract_json_payload(decoded)
        if payload.get("operation") not in {
            "lookup",
            "sum",
            "max",
            "min",
            "growth",
            "difference",
            "compare",
            "trend",
        }:
            raise ValueError("Invalid planner operation")
        return QueryPlan.model_validate({**payload, "planner_provider": self.provider})


class RuleGlossaryPlanner:
    """Deterministic multilingual query planner (provider='rule_glossary_planner')."""

    provider = "rule_glossary_planner"

    def __init__(self, glossary: ScopedGlossary | None = None) -> None:
        self.glossary = glossary or default_glossary()

    def plan(
        self,
        raw_question: str,
        *,
        response_locale: str | None = None,
        requested_view: int | str | None = "auto",
        prior_plan: QueryPlan | None = None,
        prior_answer_id: str | None = None,
        issuer: str = "*",
        parameters: dict[str, Any] | None = None,
    ) -> QueryPlan:
        norm = normalize_query(raw_question)
        lang = detect_language(raw_question)
        resp_loc = response_locale or lang
        protected = protect_slots(norm.normalized)
        exact_codes = extract_exact_codes(norm.normalized)

        # Match glossary entities, metrics, and policies using longest-match over tokens and bigrams
        entities: list[str] = []
        metric: str | None = None
        ambiguous_choices: list[dict[str, Any]] = []
        slots: dict[str, SlotValue] = {}
        words = norm.normalized.split()
        i = 0
        while i < len(words):
            matched_step = 1
            for span_len in (3, 2, 1):
                if i + span_len > len(words):
                    continue
                cand = " ".join(w.strip("?,।!()\"'") for w in words[i : i + span_len])
                if not cand:
                    continue
                ambig = self.glossary.ambiguous_acronym_targets(cand, issuer=issuer)
                if len(ambig) > 1:
                    ambiguous_choices.append(
                        {
                            "slot": "policy",
                            "surface": cand,
                            "options": [{"id": e.canonical_id, "label": e.english} for e in ambig],
                        }
                    )
                    matched_step = span_len
                    break
                mres = resolve_surface_and_inflection(cand, self.glossary, issuer=issuer)
                if mres.canonical_id:
                    if mres.canonical_id.startswith("state:") or mres.canonical_id.startswith("entity:"):
                        if mres.english and mres.english not in entities:
                            entities.append(mres.english)
                            slots[f"entity:{mres.english}"] = SlotValue(
                                raw=cand, normalized=mres.english, source=mres.match_kind, explicit=True
                            )
                    elif mres.canonical_id.startswith("metric:") and metric is None:
                        metric = mres.english
                        slots["metric"] = SlotValue(
                            raw=cand, normalized=mres.english or cand, source=mres.match_kind, explicit=True
                        )
                    elif (
                        mres.canonical_id.startswith("policy:")
                        and mres.english
                        and mres.english not in exact_codes
                    ):
                        exact_codes.append(mres.canonical_id.split(":", 1)[1])
                    matched_step = span_len
                    break
            i += matched_step

        # Extract periods
        periods: list[PeriodConstraint] = []
        for m in _YEAR_RE.finditer(norm.normalized):
            raw_lbl = m.group(1).replace(" ", "").upper()
            if not any(p.label == raw_lbl for p in periods):
                periods.append(PeriodConstraint(label=raw_lbl, calendar="issuer"))
        periods.sort(key=lambda p: p.label)

        # Follow-up inheritance ONLY from validated prior plan (never wall-clock year)
        if prior_plan is not None:
            if not periods and (
                "same year" in norm.normalized.casefold() or not re.search(r"\d{4}", norm.normalized)
            ):
                periods = list(prior_plan.periods)
            if not entities and prior_plan.entities:
                entities = list(prior_plan.entities)
            if metric is None and prior_plan.metric:
                metric = prior_plan.metric

        # Extract unit hint
        unit_m = _UNIT_HINT_RE.search(norm.normalized)
        unit = unit_m.group(1) if unit_m else None

        # Detect threshold checks (e.g. "above 18?", "above 20?")
        th_m = _THRESHOLD_RE.search(norm.normalized)
        threshold_val: str | None = None
        threshold_op: str | None = None
        if th_m:
            word = th_m.group(1).casefold()
            threshold_val = th_m.group(2)
            threshold_op = {
                "above": ">",
                "over": ">",
                "greater than": ">",
                "more than": ">",
                "at least": ">=",
                "below": "<",
                "under": "<",
                "less than": "<",
                "at most": "<=",
            }[word]

        # Determine intent & operator
        low = norm.normalized.casefold()
        intent = QueryIntent.LOOKUP
        operation = "lookup"
        if ambiguous_choices:
            intent = QueryIntent.CLARIFY
        elif threshold_val is not None:
            intent = QueryIntent.EXACT_CHECK
            operation = "compare"
        elif any(w in low for w in ("percent", "percentage", "% increase", "% growth", "growth rate")):
            intent = QueryIntent.CALCULATION
            operation = "growth"
        elif any(
            w in low
            for w in (
                "badha",
                "increase",
                "change",
                "difference",
                "grow",
                "rose",
                "fell",
                "delta",
                "कितना बढ़ा",
                "किती वाढला",
                "vs",
            )
        ):
            if len(periods) >= 2:
                intent = QueryIntent.CALCULATION
                operation = "difference"
            else:
                intent = QueryIntent.COMPARE
                operation = "difference"
        elif any(w in low for w in ("largest", "highest", "biggest", "top", "rank", "maximum", "max")):
            intent = QueryIntent.RANK
            operation = "max"
        elif any(w in low for w in ("total", "sum of", "combined", "all")):
            intent = QueryIntent.ROLLUP
            operation = "sum"
        elif any(w in low for w in ("compare", "between")):
            intent = QueryIntent.COMPARE
            operation = "compare"
        elif any(w in low for w in ("redline", "amendment", "revision diff")):
            intent = QueryIntent.DIFF
            operation = "diff"
        elif any(w in low for w in ("trend", "over time", "monotonic")):
            intent = QueryIntent.TREND
            operation = "trend"
        elif any(w in low for w in ("weighted", "decision matrix")):
            intent = QueryIntent.CALCULATION
            operation = "weighted_mean"
        elif any(w in low for w in ("workflow", "approval", "swimlane", "bpmn", "process")):
            intent = QueryIntent.PROCESS
        elif any(w in low for w in ("exact value", "exact amount")):
            intent = QueryIntent.EXACT_CHECK

        precision_req = (
            "exact" if any(w in low for w in ("exact value", "exact amount", "exact number")) else "any"
        )

        # Resolve requested view (explicit numeric, phrase match, or auto)
        resolved_view: int | str | None = requested_view
        if resolved_view in ("auto", None):
            vm = _VIEW_NUM_RE.search(norm.normalized)
            if vm:
                vid = int(vm.group(1))
                if 1 <= vid <= 100:
                    resolved_view = vid
            else:
                for phrase in sorted(_VIEW_PHRASE_HINTS, key=len, reverse=True):
                    if phrase in low:
                        resolved_view = _VIEW_PHRASE_HINTS[phrase]
                        break

        return QueryPlan(
            intent=intent,
            entities=entities,
            metric=metric,
            periods=periods,
            unit=unit,
            operation=operation,
            locale=lang,
            response_locale=resp_loc,
            requested_view=resolved_view,
            precision_requirement=precision_req,
            exact_codes=exact_codes,
            protected_literals=protected.placeholders,
            slots=slots,
            ambiguous_choices=ambiguous_choices,
            prior_answer_id=prior_answer_id,
            planner_provider=self.provider,
            threshold_value=threshold_val,
            threshold_op=threshold_op,
            parameters=dict(parameters or {}),
        )


def build_query_plan(raw_question: str, **kwargs: Any) -> QueryPlan:
    return RuleGlossaryPlanner().plan(raw_question, **kwargs)
