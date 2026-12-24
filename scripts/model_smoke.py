"""Run pinned official examples offline and save measured outputs."""

import argparse
import json
import time
from pathlib import Path

from PIL import Image

from patram_qa.readers.patram import build_patram_messages
from patram_qa.readers.weights import load_weights


def main() -> None:
    import torch

    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="var/models/patram1.5-7b")
    parser.add_argument("--precision", choices=["bf16", "nf4"], default="bf16")
    parser.add_argument("--adapter")
    opts = parser.parse_args()
    root = Path(opts.root)
    proc, model = load_weights(str(root), opts.precision, opts.adapter)
    print("Loaded", model.device, flush=True)
    cases = [
        ("lab-report.png", "Is the haemoglobin normal?"),
        ("uidai-form.png", "What is the applicant's date of birth?"),
        (
            "budget-pie-2025-26.png",
            "Which category accounts for the largest share? Answer with its name and percentage only.",
        ),
        ("budget-glance.png", "What is the title of this table? Give only the title."),
    ]
    records = []
    dest = Path("var/runs") / ("smoke-" + opts.precision + ("-adapter" if opts.adapter else "") + ".json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    for file, question in cases:
        start = time.perf_counter()
        image = Image.open(root / "examples/assets" / file).convert("RGB")
        text = proc.tokenizer.apply_chat_template(
            build_patram_messages(question, 1), tokenize=False, add_generation_prompt=True
        )
        inputs = proc(text=text, images=[image], return_tensors="pt").to(model.device)
        size = inputs["input_ids"].shape[1]
        assert "pixel_values" in inputs and size <= 28672
        with torch.inference_mode():
            tokens = model.generate(**inputs, max_new_tokens=64, do_sample=False)[:, size:]
        output = proc.post_process_image_text_to_text(tokens)[0].strip()
        if not output:
            raise RuntimeError("Empty generation")
        row = dict(
            image=file,
            question=question,
            output=output,
            precision=opts.precision,
            adapter=opts.adapter,
            input_tokens=size,
            output_tokens=tokens.shape[1],
            seconds=round(time.perf_counter() - start, 2),
            peak_bytes=torch.cuda.max_memory_allocated(),
        )
        records.append(row)
        print(row, flush=True)
        dest.write_text(json.dumps(records, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
