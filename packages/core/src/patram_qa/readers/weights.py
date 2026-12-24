"""Shared offline Patram loader. Low-memory runs are explicitly labeled."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def load_weights(root: str, precision: str, adapter: str | None = None) -> tuple[Any, Any]:
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig

    if precision not in ("bf16", "nf4"):
        raise ValueError("PATRAM_PRECISION must be bf16 or nf4")
    if precision == "nf4" and not torch.cuda.is_available():
        raise RuntimeError("NF4 profile requires CUDA")
    path = str(Path(root).resolve(strict=True))
    options: dict[str, Any] = {"local_files_only": True, "trust_remote_code": True}
    processor = AutoProcessor.from_pretrained(path, **options)
    if precision == "nf4":
        options["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_use_double_quant=True,
            # The model casts image patches to patch_embedding.weight.dtype.
            # Quantizing this layer would send uint8 patches to LayerNorm.
            llm_int8_skip_modules=["patch_embedding", "lm_head"],
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        processor.image_processor.max_crops = int(os.getenv("PATRAM_MAX_CROPS", "2"))
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    model: Any = AutoModelForImageTextToText.from_pretrained(
        path, torch_dtype=torch.bfloat16, device_map={"": device}, **options
    )
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(
            model, str(Path(adapter).resolve(strict=True)), local_files_only=True
        )
    return processor, model.eval()
