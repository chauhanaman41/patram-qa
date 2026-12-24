"""Dense cosine similarity adapters: BGE-M3 (when weights installed) and honestly labeled lexical-hash dense encoder."""

from __future__ import annotations

import hashlib
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from patram_qa.contracts.errors import ToolUnavailableError
from patram_qa.contracts.evidence import Chunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u0900-\u0DFF]+(?:[-/][A-Za-z0-9]+)*")


class LexicalHashDenseEncoder:
    """Deterministic L2-normalized dense encoder using word + char 3-gram hashing (honestly non-neural)."""

    provider = "lexical_hash_dense"

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def encode(self, texts: list[str]) -> np.ndarray:
        mat = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, txt in enumerate(texts):
            low = txt.casefold()
            tokens = _TOKEN_RE.findall(low)
            feats = list(tokens)
            for tok in tokens:
                if len(tok) >= 3:
                    for i in range(len(tok) - 2):
                        feats.append(f"#{tok[i : i + 3]}")
            for f in feats:
                digest = hashlib.blake2b(f.encode("utf-8"), digest_size=8).digest()
                idx = int.from_bytes(digest[:4], "little") % self.dim
                sign = 1.0 if (digest[4] & 1) == 0 else -1.0
                mat[row, idx] += sign
            norm = float(np.linalg.norm(mat[row]))
            if norm > 0:
                mat[row] /= norm
        return mat


@lru_cache(maxsize=2)
def load_encoder(model_dir: str, classifier: bool = False) -> tuple[Any, Any]:
    tokenizer_dir = model_dir
    if os.environ.get("PATRAM_SEARCH_BF16") == "1":
        parent = Path(model_dir)
        packed = parent / "bf16"
        if (
            not (packed / "revision.txt").exists()
            or (packed / "revision.txt").read_text() != (parent / "revision.txt").read_text()
        ):
            raise ToolUnavailableError("model_unavailable", "Missing or stale BF16 search shards")
        model_dir = str(packed)
    if not (Path(model_dir) / "config.json").is_file():
        raise ToolUnavailableError("model_unavailable", f"Missing local encoder at {model_dir}")
    from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

    loader = AutoModelForSequenceClassification if classifier else AutoModel
    return (
        AutoTokenizer.from_pretrained(tokenizer_dir, local_files_only=True),
        loader.from_pretrained(model_dir, local_files_only=True, dtype="auto").eval(),
    )


class BGEM3Embedder:
    """Adapter for BAAI/bge-m3; raises explicit ToolUnavailableError if weights/deps missing."""

    provider = "baai_bge_m3"
    dim = 1024

    def __init__(self, model_dir: str = "var/models/embedder") -> None:
        self.model_dir = model_dir

    def encode(self, texts: list[str]) -> np.ndarray:
        import torch

        tok, model = load_encoder(self.model_dir)
        rows = []
        with torch.inference_mode():
            for i in range(0, len(texts), 4):
                batch = tok(
                    texts[i : i + 4], padding=True, truncation=True, max_length=8192, return_tensors="pt"
                )
                cls = model(**batch).last_hidden_state[:, 0]
                rows.append(torch.nn.functional.normalize(cls.float(), p=2, dim=1).cpu().numpy())
        return np.concatenate(rows) if rows else np.empty((0, self.dim), dtype=np.float32)


class DenseIndex:
    def __init__(
        self, chunks: list[Chunk], encoder: LexicalHashDenseEncoder | BGEM3Embedder | None = None
    ) -> None:
        self.chunks = chunks
        self.encoder = encoder or LexicalHashDenseEncoder()
        self.vectors = (
            self.encoder.encode([c.search_text for c in chunks])
            if chunks
            else np.zeros((0, self.encoder.dim), dtype=np.float32)
        )

    def search(self, query: str, *, top_k: int = 60) -> list[tuple[Chunk, float]]:
        if not self.chunks:
            return []
        qv = self.encoder.encode([query])[0]
        sims = self.vectors @ qv
        hits = [
            (self.chunks[i], float(sims[i]))
            for i in range(len(self.chunks))
            if math.isfinite(float(sims[i])) and float(sims[i]) > 0.0
        ]
        hits.sort(key=lambda pair: (-pair[1], str(pair[0].id)))
        return hits[:top_k]
