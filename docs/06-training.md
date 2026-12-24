# 06 · Patram 1.5 integration and fine-tuning

## Fetch and prove the interface

Use [bharatgenai/Patram1.5-7B](https://huggingface.co/bharatgenai/Patram1.5-7B). Initial revision to verify is `02bef1fe7f87ee19288aacca852a7314567e3d96`. Respect gated access. The owner must accept conditions and authenticate on the model host. Never commit credentials or distribute gated weights. Fetch configuration, processor, examples, templates, license and custom Python first. Review code before enabling remote code. Download the pinned snapshot, hash it and run offline thereafter.

Start with a separate Linux CUDA environment, Python 3.11, torch 2.10.0, torchvision 0.25.0, transformers 4.57.6, accelerate, einops, Pillow, huggingface_hub and PEFT. Resolve and lock the compatible dependencies against the pinned examples. Plan a BF16 training host with 48–80 GB GPU memory, then measure actual peaks on the longest sample. A 6 GB development GPU is for client work and fixture tests. Avoid unsanctioned cloud costs.

1. Reproduce one official example using its processor and chat format. Confirm image order, placeholder syntax, whether multi-image inputs are valid, output decoding, coordinate conventions, actual token expansion and EOS. Save a sanitized golden request/response. Block the reader milestone on a failed smoke test.
2. Implement a Reader interface taking task, immutable image references, context, prompt revision, schema ID and budget. Output typed payload, raw artifact digest, model revision, adapter, token counts, timing, errors and region transforms. Use generation with sampling disabled for evaluation. Do not assume a special bounding-box token or chat template without testing.
3. Wire Patram into page layout, table/cell extraction, chart interpretation, independent detail reading, grounded span answering and visual claim verification. If the model lacks reliable geometry, align text against native/OCR boxes and verify with crops. Never fabricate boxes. Keep geometry provider in the trace.
4. Enforce 32,768 combined model tokens. Reserve 4,096 for generation and verify effective multimodal sequence length before forward. Reject truncation. For batched tasks use length buckets and enforce per-item limits. Serialize GPU calls until throughput and memory benchmarks justify batching. Fail on image-count mismatch.
5. Validate strict JSON and all anchor IDs. Allow one schema repair using the original images and validation errors, without proposing the correct value. Save both attempts and count failures. Use guide 11 prompts as task instructions inside the verified official template.

## Data preparation

Create rights-reviewed manifests for training, validation, calibration and blind test. Group by issuer, source family, template, version chain and near-duplicate page cluster before splits. Hold official development and test pages used for evaluation out of tuning. Use exact digests and perceptual near-duplicate review. Keep generated templates distinct across splits. Deny any overlap in document IDs, cropped counterparts and paraphrase families.

Start with a 200-example manually audited pilot. Target 6,000 supervised training examples after pilot validation. Use 1,200 page layout and order, 1,500 table/header extraction, 1,200 chart/legend extraction, 1,200 grounded QA and 900 verification tasks. Include whole pages, linked detail crops and tiny fonts. Within QA and verification target 35% unsupported or adversarial near misses, and 40% Indic or mixed queries. Balance exact values, ranges, units, dates, state swaps, comparable distractors and footnote reversals. Synthetic data must have generation manifests and stay below half of the final training examples. Do not train on the model's own unchecked answers.

Each JSONL example has sample_id, family_id, rights_ref, split, task, language, image_digests in model order, page_refs, crop_transforms, prompt_version, input_context, target_json, target_anchor_ids, review_status and difficulty tags. Never include target values in the input outside visible evidence. Two reviewers adjudicate all ambiguous and negative cases and audit a stratified 10% of the rest. Reject incorrect boxes, impossible comparisons and ambiguous missing labels. Keep skipped IDs and reasons.

## Adapter procedure

|Parameter|Initial decision|
|---|---|
|Base|Freeze vision encoder, projector, embeddings and output head. Inspect actual module tree. Target only language attention Q and V linear projections, using explicit fully qualified names. If fused, document verified equivalent adapters and rerun pilot.|
|LoRA|rank 16, alpha 32, dropout 0.05, no bias. BF16, gradient checkpointing, disable inference cache during training.|
|Optimization|AdamW, LR 0.00005, weight decay 0.01, cosine decay, 3% warmup, clip norm 1.0. Microbatch one, effective batch 16 across devices. Two epochs maximum, evaluation every 100 optimizer steps and epoch end.|
|Inputs|Bucket by task and visual tokens. Pilot target ≤8192 total tokens. Split overlong samples without clipping target or prerequisites. No cross-image sequence packing.|
|Selection|Seed 42 development, confirm with 17 and 73. Choose highest validation supported-answer rate among checkpoints meeting abstention, geometry and citation gates. Break ties by lower false-answer rate then smaller inference cost.|
|Recovery|On OOM reduce image batch or tile with context. Never silently resize beyond tested readability. Quantization is a separate experiment with its own frozen control.|

Build full conversations with the official processor. Derive the assistant mask from the actual template and compare token prefixes. Mask image tokens, user/system content and padding with −100. Supervise assistant JSON and terminator only. Recompute attention, position and image masks for the full sequence. Verify target decode exactly matches the label. Assert no trainable visual parameter, finite gradients, nonzero adapter update and consistent loss scaling at accumulation boundaries.

Overfit 16 reviewed examples first, inspect predictions, save and reload the adapter and compare deterministic decoded outputs. Then run pilot and full training. Save step, optimizer, RNG, LoRA config, training manifest, precision, hardware and prompt digests. Record parse failures, per-task loss, validation answers, peak allocated memory, tokens/s and runtime. Use a new cache namespace per adapter. Rerun ingestion and query stages for each full comparison. A frozen-index verifier-only test is a separate ablation.

## Promotion

Run guide 09 using identical documents, questions and budgets. Promote by swapping a versioned model and matching index pointer together. Roll back both on degraded support, new invalid anchors, schema drift or memory failure. Record even an unsuccessful tuning experiment. Publish reproducible scripts, lawful adapter artifacts where permitted, a model card with data provenance, failures and hardware, and an explicit distinction between frozen and tuned results.
