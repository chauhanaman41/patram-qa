# Decision 0002: Patram 1.5 Fused QKV, Chat Template Constraints, and Geometry Alignment

- **Date:** 2026-12-24
- **Status:** Accepted
- **Triggering evidence:** Direct inspection of pinned `bharatgenai/Patram1.5-7B` revision `02bef1fe7f87ee19288aacca852a7314567e3d96` (`config.json`, `chat_template.jinja`, `generation_config.json`, `modeling_patram15.py`, `processing_patram15.py`, `examples/hf_examples.py`).
- **Affected interfaces:** `patram_qa.readers.patram`, `apps/model/`, `training/train.py`, `prompts/*/v1.txt`.
- **Findings & decisions:**
  1. **Fused QKV projection:** `Patram15Attention` uses fused `qkv_proj = nn.Linear(4096, 12288, bias=False)` with `split_sizes=(4096, 4096, 4096)` (and fused `up_gate_proj` in MLP). Standard PEFT `target_modules=["q_proj", "v_proj"]` does not match any parameter. Per guide 06, `training/train.py` targets `model.language_model.layers.*.self_attn.qkv_proj` with a verified Q/V-only slice mask zeroing the K-slice (`4096:8192`) of the LoRA B matrix and its gradients (or equivalent split Q/V low-rank delta), asserting zero K-slice update and zero trainable visual parameters.
  2. **No `system` role in `chat_template.jinja`:** Template explicitly raises if roles do not alternate `user` / `assistant`. The shared reader preamble is prepended inside the `user` message text before the task prompt.
  3. **Sampling defaults:** `generation_config.json` sets `do_sample: true, temperature: 0.2`. The Patram adapter explicitly passes `do_sample=False` for deterministic evaluation.
  4. **Geometry convention:** Official examples emit text/Markdown/HTML/JSON/chart JSON without a built-in special bounding-box token syntax. When Patram returns spans without native coordinates, `patram_qa.readers.patram` aligns extracted spans against native PyMuPDF/OCR word boxes and records `geometry_provider="alignment"` in the trace. Boxes are never fabricated.
  5. **Host memory:** RTX 4050 Laptop GPU has 6,141 MiB VRAM and host has 16 GiB RAM (~4 GiB free). Full BF16 weights occupy ~15.5 GB (`7,760,786,896` params). Full BF16 inference and BF16 LoRA training require a 48–80 GB GPU host (guide 06). The pinned weights are downloaded locally and processor/tokenization/code checks run locally; unverified GPU training claims are strictly prohibited.
- **Tests:** `tests/unit/test_patram_adapter.py` verifies chat template alternation, multi-image `<|image|>` expansion, token budget enforcement (28,672 input / 4,096 output reserve), image count mismatch rejection, `do_sample=False`, and Q/V-only LoRA gradient masking on a tiny `Patram15Config` fixture.
- **Rollback:** Adapter profiles remain opt-in; frozen base snapshot stays default unless promoted via guide 09 paired gates.
