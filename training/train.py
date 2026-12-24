"""LoRA trainer targeting Q and V slices only of Patram 1.5's fused qkv_proj (guide 06 + decision 0002)."""

from __future__ import annotations

from typing import Any


def apply_qv_slice_mask(grad_or_weight: Any, k_start: int = 4096, k_end: int = 8192) -> Any:
    """Zero the K slice [4096:8192] of a fused qkv_proj LoRA matrix so ONLY Q and V projections adapt."""
    grad_or_weight[k_start:k_end, :] = 0
    return grad_or_weight


def check_trainable_parameters(named_params: list[tuple[str, Any]]) -> dict[str, Any]:
    """Assert zero trainable vision/adapter/embedding/lm_head params and only LM qkv_proj LoRA params."""
    forbidden = ("vision_tower", "adapter", "embed_tokens", "lm_head")
    bad: list[str] = []
    allowed: list[str] = []
    for name, param in named_params:
        if not getattr(param, "requires_grad", False):
            continue
        if any(tok in name for tok in forbidden) or ".self_attn.qkv_proj.lora_" not in name:
            bad.append(name)
        else:
            allowed.append(name)
    return {"ok": bool(allowed) and not bad, "forbidden_trainable": bad, "trainable_names": allowed}


def checked_examples(manifest: Any, *, smoke: bool = False) -> list[dict[str, Any]]:
    import hashlib
    import json
    from pathlib import Path

    from .prepare import validate_jsonl_manifest
    from .split import verify_no_family_leakage

    path = Path(manifest).resolve(strict=True)
    status = validate_jsonl_manifest(path)
    if not status["valid"] or not status["count"]:
        raise ValueError(f"Invalid or empty manifest: {status}")
    items = [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]
    ok, errors = verify_no_family_leakage(items)
    if not ok:
        raise ValueError(str(errors))
    for ex in items:
        if (
            ex["split"] != "train"
            or ex["review_status"] != ("generated_test_only" if smoke else "approved")
            or not ex["rights_ref"]
        ):
            raise ValueError("Only reviewed, rights-cleared train rows are allowed")
        if (
            ex["task"] not in {"page", "layout", "region", "chart", "table", "ground", "verify"}
            or ex["prompt_version"] != "v1"
        ):
            raise ValueError("Unknown prompt")
        if not ex["image_digests"] or not isinstance(ex["target_json"], dict):
            raise ValueError("Expected images and a structured target")
        images = []
        for digest in ex["image_digests"]:
            image = (path.parent / "images" / f"{digest}.png").resolve(strict=True)
            if (
                not image.is_relative_to(path.parent)
                or hashlib.sha256(image.read_bytes()).hexdigest() != digest
            ):
                raise ValueError("Invalid image path or digest")
            images.append(image)
        ex["images"] = images
    return items


def run_training_plan(
    config_path: str,
    manifest: str,
    output: str,
    root: str,
    precision: str = "bf16",
    seed: int = 42,
    *,
    smoke: bool = False,
) -> dict[str, Any]:
    import json
    import math
    import random
    from pathlib import Path

    import yaml

    from .prepare import validate_training_config

    validate_training_config(config_path)
    cfg = yaml.safe_load(Path(config_path).read_text())
    rows = checked_examples(manifest, smoke=smoke)
    dest = Path(output)
    if dest.exists():
        raise FileExistsError("Choose a new adapter directory")
    import torch
    from peft import LoraConfig, get_peft_model
    from PIL import Image
    from transformers import get_cosine_schedule_with_warmup

    from patram_qa.readers.patram import build_patram_messages, load_prompt_template
    from patram_qa.readers.weights import load_weights

    torch.manual_seed(seed)
    rng = random.Random(seed)
    proc, base = load_weights(root, precision)
    lora = cfg["lora"]
    opt = cfg["optimizer"]
    targets = [
        name
        for name, _ in base.named_modules()
        if name.startswith("model.language_model.layers.") and name.endswith(".self_attn.qkv_proj")
    ]
    if not targets:
        raise RuntimeError("No language QKV layers")
    model = get_peft_model(
        base,
        LoraConfig(
            r=lora["rank"],
            lora_alpha=lora["alpha"],
            lora_dropout=lora["dropout"],
            bias="none",
            target_modules=targets,
        ),
    )
    audit = check_trainable_parameters(list(model.named_parameters()))
    if not audit["ok"]:
        raise RuntimeError(str(audit))
    masks = []
    for name, p in model.named_parameters():
        if p.requires_grad and ".lora_B." in name:
            if p.shape[0] != 12288:
                raise RuntimeError("Unexpected fused QKV layout")
            apply_qv_slice_mask(p.data)
            p.register_hook(lambda g: apply_qv_slice_mask(g.clone()))
            masks.append(p)
    if len(masks) != len(targets):
        raise RuntimeError("Unmasked K slice")
    if opt["gradient_checkpointing"]:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=opt["lr"], weight_decay=opt["weight_decay"])
    accum = opt["effective_batch_size"]
    steps = math.ceil(len(rows) / accum) * opt["epochs"]
    schedule = get_cosine_schedule_with_warmup(
        optimizer, min(steps - 1, int(steps * opt["warmup_ratio"])), steps
    )
    losses = []
    for _epoch in range(opt["epochs"]):
        rng.shuffle(rows)
        for i, ex in enumerate(rows):
            images = [Image.open(pth).convert("RGB") for pth in ex["images"]]
            task = "page" if ex["task"] == "layout" else ex["task"]
            messages = build_patram_messages(load_prompt_template(task), len(images), ex["input_context"])
            prefix = proc.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            expected = json.dumps(ex["target_json"], ensure_ascii=False, separators=(",", ":"))
            prompt = proc(text=prefix, images=images, return_tensors="pt")
            full = proc(text=prefix + expected + proc.tokenizer.eos_token, images=images, return_tensors="pt")
            n = prompt.input_ids.shape[1]
            if (
                not torch.equal(prompt.input_ids, full.input_ids[:, :n])
                or full.input_ids.shape[1] > cfg["inputs"]["pilot_max_tokens"]
                or full.input_ids.shape[1] - n > 4096
            ):
                raise ValueError("Mask alignment or sequence length failure")
            batch = full.to(base.device)
            labels = batch.input_ids.clone()
            labels[:, :n] = -100
            # Materialize only supervised logits. Include the preceding token for causal shift.
            logits = model(**batch, use_cache=False, logits_to_keep=labels.shape[1] - n + 1).logits
            loss = torch.nn.functional.cross_entropy(logits[0, :-1].float(), labels[0, n:])
            if not torch.isfinite(loss):
                raise RuntimeError("Nonfinite loss")
            losses.append(loss.item())
            (loss / min(accum, len(rows) - (i // accum) * accum)).backward()
            if (i + 1) % accum == 0 or i + 1 == len(rows):
                torch.nn.utils.clip_grad_norm_(params, opt["max_grad_norm"], error_if_nonfinite=True)
                optimizer.step()
                schedule.step()
                optimizer.zero_grad(set_to_none=True)
                if any(torch.count_nonzero(p[4096:8192]).item() for p in masks):
                    raise RuntimeError("K slice changed")
    if not any(torch.count_nonzero(p).item() for p in masks):
        raise RuntimeError("No LoRA updates")
    model.save_pretrained(str(dest))
    result = dict(
        status="synthetic_smoke_only" if smoke else "trained_unpromoted",
        precision=precision,
        seed=seed,
        steps=steps,
        examples=len(rows),
        base_revision=cfg["revision"],
        losses=losses,
        peak_bytes=torch.cuda.max_memory_allocated(),
    )
    (dest / "run.json").write_text(json.dumps(result, indent=2))
    return result
