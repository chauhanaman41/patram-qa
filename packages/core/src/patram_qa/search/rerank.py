"""Multilingual reranker interface, reserved exact operand slots, page-support bonus (off by default), diversity."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

from .dense import load_encoder
from .fusion import FusedCandidate

_TOK_RE = re.compile(r"[A-Za-z0-9\u0900-\u0DFF]+(?:[-/][A-Za-z0-9]+)*")


@dataclass(frozen=True)
class RerankedCandidate:
    chunk_id: str
    fused: FusedCandidate
    score: float
    provider: str
    reserved_exact: bool = False


class FeatureCrossReranker:
    """Deterministic feature-overlap cross-scorer (honestly labeled provider='feature_cross_reranker')."""

    provider = "feature_cross_reranker"

    def rerank(
        self,
        query: str,
        candidates: list[FusedCandidate],
        *,
        top_k: int = 40,
        reserved_chunk_ids: set[str] | None = None,
        enable_page_support_bonus: bool = False,
        enable_page_diversity: bool = True,
    ) -> list[RerankedCandidate]:
        q_toks = {t.casefold() for t in _TOK_RE.findall(query)}
        reserved = reserved_chunk_ids or set()
        raw_scored: list[tuple[FusedCandidate, float, bool]] = []
        for fc in candidates:
            ch = fc.chunk
            doc_text = f"{ch.title} {ch.header_path} {ch.search_text}"
            d_toks = {t.casefold() for t in _TOK_RE.findall(doc_text)}
            overlap = len(q_toks & d_toks) / max(1, len(q_toks))
            exact_boost = 0.25 if str(ch.id) in reserved else 0.0
            score = 0.65 * overlap + 0.35 * min(1.0, fc.rrf_score * 30.0) + exact_boost
            raw_scored.append((fc, score, str(ch.id) in reserved))

        if enable_page_support_bonus:
            by_page: dict[tuple[str, int], list[float]] = defaultdict(list)
            for fc, sc, _ in raw_scored:
                by_page[(str(fc.chunk.version_id), fc.chunk.page_index)].append(max(0.0, sc))
            adjusted: list[tuple[FusedCandidate, float, bool]] = []
            for fc, sc, is_res in raw_scored:
                top3 = sorted(by_page[(str(fc.chunk.version_id), fc.chunk.page_index)], reverse=True)[:3]
                while len(top3) < 3:
                    top3.append(0.0)
                bonus = sum(top3) / 3.0
                adjusted.append((fc, sc + bonus * 0.15, is_res))
            raw_scored = adjusted

        raw_scored.sort(key=lambda item: (-item[1], -item[0].rrf_score, str(item[0].chunk.id)))
        selected = raw_scored[:top_k]

        # Guarantee reserved exact operand hits survive the top-k cutoff (C07).
        selected_ids = {str(fc.chunk.id) for fc, _, _ in selected}
        for item in raw_scored[top_k:]:
            fc, sc, is_res = item
            if is_res and str(fc.chunk.id) not in selected_ids:
                # Replace lowest non-reserved item
                replace_idx = next(
                    (i for i in range(len(selected) - 1, -1, -1) if not selected[i][2]),
                    None,
                )
                if replace_idx is not None:
                    selected_ids.discard(str(selected[replace_idx][0].chunk.id))
                    selected[replace_idx] = item
                    selected_ids.add(str(fc.chunk.id))
                else:
                    selected.append(item)

        if enable_page_diversity and len(selected) >= 2:
            pages = {(str(fc.chunk.version_id), fc.chunk.page_index) for fc, _, _ in selected}
            if len(pages) == 1:
                first_page = next(iter(pages))
                alt = next(
                    (
                        it
                        for it in raw_scored[top_k:]
                        if (str(it[0].chunk.version_id), it[0].chunk.page_index) != first_page
                    ),
                    None,
                )
                if alt is not None and not selected[-1][2]:
                    selected[-1] = alt

        selected.sort(key=lambda item: (-item[1], -item[0].rrf_score, str(item[0].chunk.id)))
        return [
            RerankedCandidate(
                chunk_id=str(fc.chunk.id),
                fused=fc,
                score=round(sc, 6),
                provider=self.provider,
                reserved_exact=is_res,
            )
            for fc, sc, is_res in selected
        ]


class BGEReranker:
    """Adapter for BAAI/bge-reranker-v2-m3; raises ToolUnavailableError when weights missing."""

    provider = "baai_bge_reranker_v2_m3"

    def __init__(self, model_dir: str = "var/models/reranker") -> None:
        self.model_dir = model_dir

    def rerank(
        self,
        query: str,
        candidates: list[FusedCandidate],
        *,
        top_k: int = 40,
        reserved_chunk_ids: set[str] | None = None,
        enable_page_support_bonus: bool = False,
        enable_page_diversity: bool = True,
    ) -> list[RerankedCandidate]:
        import torch

        tokenizer, model = load_encoder(self.model_dir, True)
        ranked = []
        reserved = reserved_chunk_ids or set()
        with torch.inference_mode():
            for offset in range(0, len(candidates), 4):
                group = candidates[offset : offset + 4]
                texts = [f"{fc.chunk.title} {fc.chunk.header_path} {fc.chunk.search_text}" for fc in group]
                batch = tokenizer(
                    [query] * len(group),
                    texts,
                    padding=True,
                    truncation=True,
                    max_length=1024,
                    return_tensors="pt",
                )
                scores = model(**batch).logits.view(-1).sigmoid().tolist()
                for fc, score in zip(group, scores, strict=True):
                    key = str(fc.chunk.id)
                    ranked.append(RerankedCandidate(key, fc, score, self.provider, key in reserved))

        def page(r: RerankedCandidate) -> tuple[str, int]:
            return str(r.fused.chunk.version_id), r.fused.chunk.page_index

        support: dict[tuple[str, int], float] = {}
        if enable_page_support_bonus:
            for k in {page(r) for r in ranked}:
                support[k] = sum(sorted((r.score for r in ranked if page(r) == k), reverse=True)[:3]) / 3
        ranked.sort(key=lambda r: (not r.reserved_exact, -r.score - support.get(page(r), 0), r.chunk_id))
        selected = ranked[:top_k]
        if (
            enable_page_diversity
            and len(selected) > 1
            and len({page(r) for r in selected}) == 1
            and not selected[-1].reserved_exact
        ):
            other = next((r for r in ranked[top_k:] if page(r) != page(selected[0])), None)
            if other:
                selected[-1] = other
        return selected
