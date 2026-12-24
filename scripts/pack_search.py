"""Build small local BF16 search shards from the pinned CPU models."""

import gc
from pathlib import Path

import torch
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer


def main():
    for name, loader in [("embedder", AutoModel), ("reranker", AutoModelForSequenceClassification)]:
        root = Path("var/models") / name
        dest = root / "bf16"
        rev = (root / "revision.txt").read_text()
        tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True)
        model = loader.from_pretrained(root, local_files_only=True, dtype=torch.bfloat16)
        model.save_pretrained(dest, safe_serialization=True, max_shard_size="256MB")
        tokenizer.save_pretrained(dest)
        (dest / "revision.txt").write_text(rev)
        print("Packed", name, flush=True)
        del model, tokenizer
        gc.collect()


if __name__ == "__main__":
    main()
