"""Run real QLoRA updates against generated labels. Outputs are never production candidates."""

import hashlib
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from training.train import run_training_plan


def main() -> None:
    os.environ["PATRAM_MAX_CROPS"] = "1"
    work = Path("var/runs/training-smoke")
    (work / "images").mkdir(exist_ok=True, parents=True)
    rows = []
    for i, (location, value) in enumerate([("Lake", 31), ("River", 64), ("North", 17), ("West", 88)]):
        image = Image.new("RGB", (360, 180), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=20)
        draw.text((20, 30), "2021  /  Intake (litres)", font=font, fill="black")
        draw.text((20, 95), location, font=font, fill="black")
        draw.text((265, 95), str(value), font=font, fill="black")
        png = work / "case.png"
        image.save(png)
        digest = hashlib.sha256(png.read_bytes()).hexdigest()
        (work / "images" / (digest + ".png")).write_bytes(png.read_bytes())
        rows.append(
            dict(
                sample_id=str(i),
                family_id="isolated-smoke",
                rights_ref="generated",
                review_status="generated_test_only",
                split="train",
                task="ground",
                language="en",
                image_digests=[digest],
                page_refs=[1],
                crop_transforms=[],
                prompt_version="v1",
                input_context={"question": f"What was the 2021 intake at {location}?"},
                target_json={
                    "decision": "supported",
                    "observations": [
                        {"entity": location, "value": str(value), "unit": "litres", "period": "2021"}
                    ],
                    "anchor_refs": ["page-1"],
                    "missing_slots": [],
                },
                target_anchor_ids=["page-1"],
                difficulty_tags=["generated"],
            )
        )
    path = work / "smoke.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(
        run_training_plan(
            "configs/training.yaml",
            str(path),
            str(work / "adapter"),
            os.environ.get("MODEL_ROOT", "var/models/patram1.5-7b"),
            "nf4",
            smoke=True,
        )
    )


if __name__ == "__main__":
    main()
