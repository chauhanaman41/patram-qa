"""BM25 lexical scorer (k1=1.2, b=0.75, field boosts) and exact case/leading-zero identifier search."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from patram_qa.contracts.evidence import Chunk

_WORD_RE = re.compile(r"[A-Za-z0-9\u0900-\u0DFF]+(?:[-/][A-Za-z0-9]+)*")


def tokenize_bm25(text: str) -> list[str]:
    return [m.group(0).casefold() for m in _WORD_RE.finditer(text)]


class BM25Index:
    """In-memory BM25 matching guide 05 boosts: title^3, header_path^2, entity_aliases^2, body^1."""

    def __init__(self, chunks: list[Chunk], *, k1: float = 1.2, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.chunks = chunks
        self.doc_tokens: list[Counter[str]] = []
        self.doc_len: list[int] = []
        self.df: Counter[str] = Counter()
        self.postings: dict[str, list[int]] = defaultdict(list)
        for ch in chunks:
            counts: Counter[str] = Counter()
            for tok in tokenize_bm25(ch.title):
                counts[tok] += 3
            for tok in tokenize_bm25(ch.header_path):
                counts[tok] += 2
            for alias in ch.entity_aliases:
                for tok in tokenize_bm25(alias):
                    counts[tok] += 2
            for tok in tokenize_bm25(ch.search_text):
                counts[tok] += 1
            self.doc_tokens.append(counts)
            dl = sum(counts.values())
            self.doc_len.append(dl)
            for term in counts:
                self.df[term] += 1
                self.postings[term].append(len(self.doc_tokens) - 1)
        self.avgdl = (sum(self.doc_len) / len(self.doc_len)) if self.doc_len else 1.0
        self.n_docs = len(chunks)

    def search(self, query: str, *, top_k: int = 60) -> list[tuple[Chunk, float]]:
        q_tokens = tokenize_bm25(query)
        if not q_tokens or not self.chunks:
            return []
        scores: list[tuple[Chunk, float]] = []
        terms = sorted(set(q_tokens))
        for idx in {i for term in terms for i in self.postings.get(term, [])}:
            ch = self.chunks[idx]
            counts = self.doc_tokens[idx]
            dl = self.doc_len[idx]
            score = 0.0
            for qt in terms:
                tf = counts.get(qt, 0)
                if tf <= 0:
                    continue
                df = self.df.get(qt, 0)
                idf = math.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5))
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / max(1e-9, self.avgdl)))
                score += idf * (tf * (self.k1 + 1.0)) / max(1e-9, denom)
            if score > 0.0:
                scores.append((ch, score))
        scores.sort(key=lambda pair: (-pair[1], str(pair[0].id)))
        return scores[:top_k]


def exact_identifier_search(
    chunks: list[Chunk],
    exact_codes: list[str],
    *,
    fiscal_period: str | None = None,
) -> list[Chunk]:
    """Complete-token case-preserving identifier lookup (AB-007 != AB-07 != AB-007A)."""
    if not exact_codes:
        return []
    wanted = set(exact_codes)
    hits: list[Chunk] = []
    for ch in chunks:
        code_set = set(ch.exact_codes)
        # Also scan raw text with strict non-alphanumeric boundary checks
        raw_matched = False
        for code in wanted:
            if code in code_set:
                raw_matched = True
                break
            pat = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(code)}(?![A-Za-z0-9-])")
            if pat.search(ch.raw_text or ch.search_text):
                raw_matched = True
                break
        if not raw_matched:
            continue
        if fiscal_period and ch.fiscal_period and ch.fiscal_period.casefold() != fiscal_period.casefold():
            continue
        hits.append(ch)
    hits.sort(key=lambda c: str(c.id))
    return hits
