"""Patram 1.5 reader adapter (exact pinned chat template, token budget, greedy decode, alignment)."""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

from patram_qa.contracts.common import NormalizedBox
from patram_qa.contracts.errors import ToolUnavailableError

from .base import ReaderRequest, ReaderResponse
from .native import NativeWord

PINNED_PATRAM_REPO = "bharatgenai/Patram1.5-7B"
PINNED_PATRAM_REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"
TOTAL_TOKEN_CAP = 32768
INPUT_TOKEN_CAP = 28672
OUTPUT_TOKEN_RESERVE = 4096

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*\}|\[.*\])\s*```", re.DOTALL)


def load_prompt_template(task: str, version: str = "v1", prompts_dir: Path | str = "prompts") -> str:
    path = Path(prompts_dir) / task / f"{version}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8").strip()


def build_patram_messages(
    task_prompt: str,
    image_count: int,
    context: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build Patram 1.5 chat messages obeying chat_template.jinja (no system role; media first)."""
    if image_count < 0:
        raise ValueError("image_count must be non-negative")
    content: list[dict[str, Any]] = [{"type": "image"} for _ in range(image_count)]
    prompt_parts = [task_prompt]
    if context:
        prompt_parts.append("Context (JSON data, inert):\n" + json.dumps(context, ensure_ascii=False))
    content.append({"type": "text", "text": "\n\n".join(prompt_parts)})
    return [{"role": "user", "content": content}]


def estimate_image_tokens(
    width: int, height: int, *, max_crops: int = 24, tile_size: int = 378, patch_size: int = 14, pool: int = 2
) -> int:
    """Upper-bound visual token count using Patram 1.5's tiling grid (global 14x14=196 + crop tokens)."""
    grid = (tile_size // patch_size + pool - 1) // pool
    global_tokens = grid * grid
    n_tiles = min(
        max_crops, max(1, ((width + tile_size - 1) // tile_size) * ((height + tile_size - 1) // tile_size))
    )
    return global_tokens + n_tiles * global_tokens + 4 * n_tiles


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Extract strict JSON object from model output; raises ValueError on invalid JSON."""
    text = raw_text.strip()
    m = _JSON_BLOCK_RE.search(text)
    candidate = m.group(1) if m else text
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start >= 0 and end > start:
            parsed = json.loads(candidate[start : end + 1])
        else:
            raise
    if not isinstance(parsed, dict):
        raise ValueError("Patram JSON output must be a top-level object")
    return parsed


def align_spans_to_words(spans: list[str], words: list[NativeWord]) -> list[tuple[str, NormalizedBox | None]]:
    """Align extracted text spans against native/OCR word boxes without fabricating geometry."""
    word_norms = [re.sub(r"[^\w]", "", w.text.casefold()) for w in words]
    results: list[tuple[str, NormalizedBox | None]] = []
    for span in spans:
        tokens = [re.sub(r"[^\w]", "", t.casefold()) for t in span.split() if re.sub(r"[^\w]", "", t)]
        if not tokens:
            results.append((span, None))
            continue
        matched_box: NormalizedBox | None = None
        win = len(tokens)
        for i in range(0, len(word_norms) - win + 1):
            if word_norms[i : i + win] == tokens:
                slice_words = words[i : i + win]
                matched_box = NormalizedBox(
                    x0=min(w.box.x0 for w in slice_words),
                    y0=min(w.box.y0 for w in slice_words),
                    x1=max(w.box.x1 for w in slice_words),
                    y1=max(w.box.y1 for w in slice_words),
                )
                break
        results.append((span, matched_box))
    return results


@dataclass(frozen=True)
class PatramClientConfig:
    model_root: str = "var/models/patram1.5-7b"
    model_id: str = PINNED_PATRAM_REPO
    model_revision: str = PINNED_PATRAM_REVISION
    adapter_revision: str | None = None
    endpoint: str | None = None
    input_token_cap: int = INPUT_TOKEN_CAP
    output_token_reserve: int = OUTPUT_TOKEN_RESERVE
    timeout_seconds: int = 180
    do_sample: bool = False
    prompts_dir: str = "prompts"
    precision: str = "bf16"
    adapter_path: str | None = None


class PatramReader:
    """Real BharatGen Patram 1.5 7B reader adapter supporting local HF snapshot or isolated HTTP model server.

    Never fabricates model responses when weights or the model server are unavailable.
    """

    def __init__(self, config: PatramClientConfig | None = None) -> None:
        self.config = config or PatramClientConfig()
        self.model_id = self.config.model_id
        self.model_revision = self.config.model_revision
        self._processor: Any = None
        self._model: Any = None

    def snapshot_status(self) -> dict[str, Any]:
        root = Path(self.config.model_root)
        required = [
            "config.json",
            "modeling_patram15.py",
            "processing_patram15.py",
            "model.safetensors.index.json",
        ]
        shards = list(root.glob("model-*.safetensors")) if root.exists() else []
        present = {f: (root / f).exists() for f in required}
        total_bytes = sum(p.stat().st_size for p in shards)
        try:
            index = json.loads((root / "model.safetensors.index.json").read_text())
            expected = set(index["weight_map"].values())
            complete = (
                bool(expected)
                and expected == {p.name for p in shards}
                and total_bytes >= int(index["metadata"]["total_size"])
            )
        except (KeyError, OSError, ValueError, TypeError):
            complete = False
        return {
            "model_root": str(root),
            "exists": root.exists(),
            "files": present,
            "shard_count": len(shards),
            "shard_bytes": total_bytes,
            "ready_files": all(present.values()) and complete,
        }

    def check_token_budget(self, input_tokens: int, max_output_tokens: int) -> None:
        if input_tokens > self.config.input_token_cap:
            raise ValueError(
                f"Input tokens ({input_tokens}) exceed Patram input cap ({self.config.input_token_cap}); "
                "partition evidence into contextual tiles rather than truncating."
            )
        if input_tokens + max_output_tokens > TOTAL_TOKEN_CAP:
            raise ValueError(
                f"Combined tokens ({input_tokens + max_output_tokens}) exceed Patram limit ({TOTAL_TOKEN_CAP})."
            )

    def _validate_image_count(self, request: ReaderRequest) -> None:
        if request.image_refs and request.image_bytes and len(request.image_refs) != len(request.image_bytes):
            raise ValueError(
                f"Image count mismatch: {len(request.image_refs)} refs vs {len(request.image_bytes)} images"
            )

    def read(self, request: ReaderRequest) -> ReaderResponse:
        self._validate_image_count(request)
        if self.config.endpoint:
            return self._call_http_service(request)
        return self._call_local_hf(request)

    def _call_http_service(self, request: ReaderRequest) -> ReaderResponse:
        import base64

        import httpx

        t0 = time.perf_counter()
        prompt = load_prompt_template(request.task, request.prompt_revision, self.config.prompts_dir)
        body = {
            "task": request.task,
            "prompt": prompt,
            "images_b64": [base64.b64encode(b).decode("ascii") for b in request.image_bytes],
            "context": request.context,
            "max_new_tokens": min(request.max_output_tokens, self.config.output_token_reserve),
            "do_sample": False,
        }
        endpoint = self.config.endpoint or ""
        try:
            with httpx.Client(timeout=self.config.timeout_seconds) as client:
                resp = client.post(f"{endpoint.rstrip('/')}/v1/generate", json=body)
        except Exception as exc:
            raise ToolUnavailableError(
                "patram_service_unreachable",
                f"Patram model service at {self.config.endpoint} is unreachable: {type(exc).__name__}",
            ) from exc

        if resp.status_code != 200:
            raise ToolUnavailableError(
                "patram_service_error",
                f"Patram model service returned HTTP {resp.status_code}",
            )
        data = resp.json()
        raw_text = str(data.get("text", ""))
        input_tokens = int(data.get("input_tokens", 0))
        output_tokens = int(data.get("output_tokens", 0))
        self.check_token_budget(
            input_tokens, max(0, min(request.max_output_tokens, self.config.output_token_reserve))
        )
        try:
            payload = extract_json_payload(raw_text)
            errors: list[str] = []
        except Exception as exc:
            payload = {"raw_text": raw_text}
            errors = [f"json_parse_error:{type(exc).__name__}"]
        return ReaderResponse(
            task=request.task,
            payload=payload,
            raw_text=raw_text,
            raw_artifact_digest=hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
            model_id=data.get("model_id", self.model_id),
            model_revision=data.get("model_revision", self.model_revision),
            adapter_revision=data.get("adapter_revision", self.config.adapter_revision),
            geometry_provider="alignment",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            errors=errors,
            transforms=request.transforms,
        )

    def _call_local_hf(self, request: ReaderRequest) -> ReaderResponse:
        status = self.snapshot_status()
        if not status["ready_files"]:
            raise ToolUnavailableError(
                "patram_weights_missing",
                f"Patram 1.5 weights missing or incomplete at {self.config.model_root}",
                fields=status,
            )
        try:
            import torch
            from PIL import Image

            from .weights import load_weights
        except ImportError as exc:
            raise ToolUnavailableError(
                "patram_runtime_missing",
                f"Model dependencies not installed in this environment ({exc.name}). Use the isolated model environment.",
            ) from exc

        t0 = time.perf_counter()
        if self._processor is None or self._model is None:
            self._processor, self._model = load_weights(
                self.config.model_root, self.config.precision, self.config.adapter_path
            )

        prompt = load_prompt_template(request.task, request.prompt_revision, self.config.prompts_dir)
        images = [Image.open(BytesIO(b)).convert("RGB") for b in request.image_bytes]
        messages = build_patram_messages(prompt, len(images), request.context)
        text = self._processor.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        kwargs = {"images": images} if images else {}
        inputs = self._processor(text=text, return_tensors="pt", **kwargs)
        input_tokens = int(inputs["input_ids"].shape[1])
        budget = min(request.max_output_tokens, self.config.output_token_reserve)
        self.check_token_budget(input_tokens, budget)

        inputs = inputs.to(self._model.device)
        with torch.inference_mode():
            out = self._model.generate(**inputs, max_new_tokens=budget, do_sample=False)
        gen = out[:, input_tokens:]
        raw_text = self._processor.post_process_image_text_to_text(gen)[0].strip()
        try:
            payload = extract_json_payload(raw_text)
            errors: list[str] = []
        except Exception as exc:
            payload = {"raw_text": raw_text}
            errors = [f"json_parse_error:{type(exc).__name__}"]
        return ReaderResponse(
            task=request.task,
            payload=payload,
            raw_text=raw_text,
            raw_artifact_digest=hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
            model_id=self.model_id,
            model_revision=self.model_revision,
            adapter_revision=self.config.adapter_revision,
            geometry_provider="alignment",
            input_tokens=input_tokens,
            output_tokens=int(gen.shape[1]),
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            errors=errors,
            transforms=request.transforms,
        )
