"""Isolated FastAPI model service for Patram 1.5 (strict greedy decode, zero fake fallback)."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .limits import MAX_CONCURRENCY, OUTPUT_TOKEN_RESERVE, enforce_limits
from .registry import ModelRegistryEntry
from .scheduler import SerialGPUScheduler

app = FastAPI(title="Patram 1.5 Model Service", version="0.1.0")
_registry = ModelRegistryEntry(
    model_root=os.environ.get("MODEL_ROOT", "var/models/patram1.5-7b"),
    model_revision=os.environ.get("MODEL_REVISION", "02bef1fe7f87ee19288aacca852a7314567e3d96"),
    adapter_revision=os.environ.get("ADAPTER_REVISION") or None,
)
_scheduler = SerialGPUScheduler(concurrency=MAX_CONCURRENCY)


@lru_cache(maxsize=1)
def _load() -> tuple[Any, Any]:
    from patram_qa.readers.weights import load_weights

    path = os.environ.get("ADAPTER_PATH")
    if bool(path) != bool(_registry.adapter_revision):
        raise RuntimeError("Set ADAPTER_PATH and ADAPTER_REVISION together")
    return load_weights(_registry.model_root, os.getenv("PATRAM_PRECISION", "bf16"), path)


class GenerateRequest(BaseModel):
    task: str
    prompt: str
    images_b64: list[str] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    max_new_tokens: int = Field(default=OUTPUT_TOKEN_RESERVE, ge=1, le=OUTPUT_TOKEN_RESERVE)
    do_sample: bool = False


@app.get("/health/live")
def live() -> dict[str, object]:
    return {
        "status": "ok",
        "model_id": _registry.model_id,
        "model_revision": _registry.model_revision,
        "weights_ready": _registry.verify_files(),
        "precision": os.getenv("PATRAM_PRECISION", "bf16"),
        "adapter_revision": _registry.adapter_revision,
    }


@app.post("/v1/generate")
def generate(req: GenerateRequest) -> dict[str, object]:
    if req.do_sample:
        raise HTTPException(status_code=400, detail="Evaluation server enforces do_sample=False")
    if not _registry.verify_files():
        raise HTTPException(status_code=503, detail="Patram 1.5 weights not available locally")
    try:
        import torch
    except ImportError as exc:
        raise HTTPException(status_code=503, detail=f"Model runtime missing: {exc.name}") from exc

    from .processor import decode_b64_images, prepare_chat_payload

    with _scheduler.acquire():
        images = decode_b64_images(req.images_b64)
        processor, model = _load()
        messages = prepare_chat_payload(req.prompt, len(images), req.context or None)
        text = processor.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        kwargs = {"images": images} if images else {}
        inputs = processor(text=text, return_tensors="pt", **kwargs)
        in_toks = int(inputs["input_ids"].shape[1])
        budget = enforce_limits(in_toks, req.max_new_tokens)
        inputs = inputs.to(model.device)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=budget, do_sample=False)
        gen = out[:, in_toks:]
        decoded = processor.post_process_image_text_to_text(gen)[0].strip()
        return {
            "text": decoded,
            "model_id": _registry.model_id,
            "model_revision": _registry.model_revision,
            "adapter_revision": _registry.adapter_revision,
            "input_tokens": in_toks,
            "output_tokens": int(gen.shape[1]),
            "precision": os.getenv("PATRAM_PRECISION", "bf16"),
        }
