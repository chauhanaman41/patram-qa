"""Frozen stratified ChartQA reader-only diagnostic. Gold is read after generation."""

import argparse
import hashlib
import io
import json
import os
import random
import time
from pathlib import Path

from evaluation.score import compute_chartqa_relaxed
from patram_qa.readers.patram import PINNED_PATRAM_REVISION, build_patram_messages
from patram_qa.readers.weights import load_weights

SOURCE = Path("var/datasets/chartqa-test.parquet")
SHA = "efcf31333368c485eb569ec7bd4cc3694bd0e8e1a06c503124b51d27c924491d"
PROMPT = "Answer the chart question with only the shortest answer, without explanation. If the chart does not support the answer, output not found.\n"
NAMES = ["human", "machine"]


def sample(groups):
    rng = random.Random(42)
    rows = [i for group in range(2) for i in rng.sample([i for i, g in enumerate(groups) if g == group], 100)]
    rng.shuffle(rows)
    return rows


def main():
    import pyarrow as pa
    import pyarrow.parquet as pq
    import torch
    import transformers
    from PIL import Image

    parser = argparse.ArgumentParser()
    parser.add_argument("--precision", choices=["nf4", "bf16"], default="nf4")
    parser.add_argument("--root", default="var/models/patram-small-shards")
    args = parser.parse_args()
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA:
        raise ValueError("ChartQA split mismatch")
    data = pq.read_table(SOURCE, columns=["image", "query", "human_or_machine"])
    groups = data["human_or_machine"].to_pylist()
    rows = sample(groups)
    out = Path("var/runs/chartqa") / args.precision
    out.mkdir(parents=True, exist_ok=True)
    manifest = dict(
        dataset="HuggingFaceM4/ChartQA",
        revision="b605b6e08b57faf4359aeb2fe6a3ca595f99b6c5",
        split="test",
        sha256=SHA,
        rows=rows,
        seed=42,
        prompt=PROMPT,
        metric="evaluation.score.compute_chartqa_relaxed at 5%, any reference",
        precision=args.precision,
        model=PINNED_PATRAM_REVISION,
        torch=torch.__version__,
        transformers=transformers.__version__,
        pyarrow=pa.__version__,
        max_new_tokens=32,
        max_crops=2,
        device=torch.cuda.get_device_name(),
    )
    pin = out / "manifest.json"
    if pin.exists() and json.loads(pin.read_text()) != manifest:
        raise ValueError("Run configuration changed")
    pin.write_text(json.dumps(manifest, indent=2))
    path = out / "predictions.jsonl"
    records = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    if [r["index"] for r in records] != rows[: len(records)]:
        raise ValueError("Prediction order mismatch")
    if len(records) < len(rows):
        os.environ["PATRAM_MAX_CROPS"] = "2"
        proc, model = load_weights(args.root, args.precision)
        proc.image_processor.max_crops = 2
        with torch.inference_mode(), path.open("a", encoding="utf-8") as f:
            for i in rows[len(records) :]:
                start = time.monotonic()
                image = Image.open(io.BytesIO(data["image"][i].as_py()["bytes"])).convert("RGB")
                question = PROMPT + data["query"][i].as_py()
                text = proc.tokenizer.apply_chat_template(
                    build_patram_messages(question, 1), tokenize=False, add_generation_prompt=True
                )
                inputs = proc(text=text, images=[image], return_tensors="pt").to(model.device)
                n = inputs["input_ids"].shape[1]
                if n > 28672 or "pixel_values" not in inputs:
                    raise ValueError(i)
                tokens = model.generate(**inputs, max_new_tokens=32, do_sample=False)[:, n:]
                answer = proc.post_process_image_text_to_text(tokens)[0].strip()
                record = dict(
                    index=i,
                    prediction=answer,
                    seconds=round(time.monotonic() - start, 3),
                    generated_tokens=tokens.shape[1],
                )
                records.append(record)
                print(json.dumps(record), file=f, flush=True)
                print(len(records), round(record["seconds"], 2), flush=True)
                del inputs, tokens, image
                if len(records) % 8 == 0:
                    import gc

                    gc.collect()
                    torch.cuda.empty_cache()
    labels = pq.read_table(SOURCE, columns=["label"])["label"]
    scores = {}
    for group, name in enumerate([*NAMES, "combined"]):
        subset = [r for r in records if group == 2 or groups[r["index"]] == group]
        hits = sum(
            any(compute_chartqa_relaxed(r["prediction"], ref) for ref in labels[r["index"]].as_py())
            for r in subset
        )
        scores[name] = dict(
            correct=hits,
            total=len(subset),
            relaxed=hits / len(subset),
            abstained=sum(r["prediction"] == "not found" for r in subset),
            empty=sum(not r["prediction"] for r in subset),
        )
    summary = dict(
        scope="ChartQA test subset, direct reader only",
        precision=args.precision,
        seed=42,
        sha256=SHA,
        scores=scores,
    )
    (out / "scores.json").write_text(json.dumps(summary, indent=2))
    print(summary)


if __name__ == "__main__":
    main()
