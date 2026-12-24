"""Evaluate the serving lexical ranker across pooled FinQA pages without gold features."""

import hashlib
import json
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from patram_qa.contracts.evidence import Chunk
from patram_qa.search.lexical import BM25Index, tokenize_bm25

from .bootstrap import paired_family_bootstrap


def evaluate_finqa(source: Path, output: Path) -> dict[str, Any]:
    return _evaluate(source, output, held_out=False)


def confirm_finqa() -> dict[str, Any]:
    """Single authorized local run. Never overwrite or retry a started test."""
    output = Path("var/runs/finqa-test")
    return _evaluate(Path("var/datasets/finqa-test.json"), output, held_out=True)


def _evaluate(source: Path, output: Path, *, held_out: bool) -> dict[str, Any]:
    raw = source.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if held_out:
        if sha != "831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc":
            raise ValueError("Expected FinQA test at 0f16e2867befa6840783e58be38c9efb9229d742")
    elif sha != "a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51":
        raise ValueError("Expected the pinned FinQA dev.json split")
    items = json.loads(raw)
    pages: dict[str, Any] = {}
    for x in items:
        page = x["id"].split(".pdf")[0]
        data = (x["pre_text"] + x["post_text"], x["table"])
        if pages.setdefault(page, data) != data:
            raise ValueError("Inconsistent duplicate page")
    output.mkdir(exist_ok=True, parents=True)
    if held_out:
        with (output / "started.json").open("x") as f:
            json.dump(
                {
                    "split": "test",
                    "sha256": sha,
                    "baseline": "363cb0a",
                    "k": 5,
                    "seed": 42,
                    "resamples": 10000,
                    "primary": "header_row vs row",
                },
                f,
            )
    records = [{"id": x["id"], "family_id": x["id"].split("/")[0]} for x in items]
    scores = {}
    for mode in ["row", "header_row", "markdown", "html", "json"]:
        chunks = []
        ids = {}
        for page, (texts, table) in pages.items():
            entries = {f"text_{i}": t for i, t in enumerate(texts)}
            for i, row in enumerate(table):
                pairs = list(zip(table[0], row, strict=True))
                entries[f"table_{i}"] = {
                    "row": " ".join(row),
                    "header_row": " ".join(table[0] + row),
                    "markdown": " | ".join(table[0] + row),
                    "html": "<tr>" + "".join(f"<th>{k}</th><td>{v}</td>" for k, v in pairs) + "</tr>",
                    "json": json.dumps(pairs, ensure_ascii=False),
                }[mode]
            for key, body in entries.items():
                uid = uuid5(NAMESPACE_URL, page + "#" + key)
                ids[uid] = (page, key)
                chunks.append(
                    Chunk(
                        id=uid,
                        snapshot_id=uuid5(NAMESPACE_URL, sha),
                        version_id=uuid5(NAMESPACE_URL, page),
                        page_index=0,
                        search_text=body,
                        token_count=len(tokenize_bm25(body)),
                    )
                )
        index = BM25Index(chunks)
        total = 0
        page_hits = 0
        for rec, x in zip(records, items, strict=True):
            hits = [ids[ch.id] for ch, _ in index.search(x["qa"]["question"], top_k=5)]
            page = x["id"].split(".pdf")[0]
            gold = {(page, k) for k in x["qa"]["gold_inds"]}
            if not gold:
                raise ValueError("Missing reference evidence")
            rec[mode] = int(gold.issubset(hits))
            rec[mode + "_hits"] = hits
            total += rec[mode]
            page_hits += any(p == page for p, k in hits)
        scores[mode] = {
            "complete": total,
            "complete_at_5": total / len(items),
            "page_at_5": page_hits / len(items),
        }
    result = dict(
        dataset="FinQA test" if held_out else "FinQA dev",
        sha256=sha,
        questions=len(items),
        pages=len(pages),
        records=len(chunks),
        metric="Pooled supplied-record retrieval only",
        scores=scores,
        header_vs_row=paired_family_bootstrap(records, arm_a_key="row", arm_b_key="header_row"),
    )
    (output / "predictions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    (output / "scores.json").write_text(json.dumps(result, indent=2))
    return result
