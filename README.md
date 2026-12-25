# PATRAM QA — Patram 1.5 Multi-Document Question Answering

Evidence-grounded multi-document QA powered by BharatGen Patram 1.5 7B (NF4, local-first) with native PDF geometry, 300 DPI crop verification, and strict `not found` abstention — achieving **+11.25 pp** complete@5 evidence retrieval on held-out FinQA (`329 → 458 / 1,147`, 95% CI `[8.79, 13.67]`, retrieval only) and **130/200 (65.0%)** relaxed accuracy on a direct ChartQA NF4 subset. **Track 2: Read, then retrieve.**

[Video walkthrough](artifacts/public/submission/patram-walkthrough.mp4) | [Write-up (2-page PDF)](artifacts/public/submission/report.pdf) | [Live frontend demo](https://patram-qa-web.chauhanaman41.workers.dev) | [Measurements JSON](artifacts/public/submission/measurements.json) | [Limitations](docs/limitations.md) | [Reviewer FAQ](docs/review-faq.md)

> [!NOTE]
> The hosted demo serves the static frontend with exact recorded replays only. The live FastAPI + Patram 1.5 NF4 backend runs locally on `http://127.0.0.1:8000/`. `patram-walkthrough.mp4` (51s) and `report.pdf` predate the December held-out FinQA test, ChartQA NF4 subset, and scan-recovery validation.

## Problem and user

Analysts, auditors, policy researchers, and finance teams ask exact numerical, comparative, and exception-sensitive questions across dense English PDFs — including annual reports, budgets, scanned tables, and charts — often in English, Hinglish, or Indian languages.

Generic RAG pipelines break on these documents in four repeatable ways:
1. **Context loss:** stripped table headers detach numbers from their period, entity, unit, and footnote exclusions.
2. **Whole-page OCR drops:** baseline Tesseract missed entire ruled table bodies on image-only pages.
3. **Near-miss hallucination:** similar vector chunks from a wrong state, wrong year, or subtotal pass similarity thresholds and produce fluent but false answers.
4. **Language and identifier drift:** naive translation or stemming corrupts exact codes (`AB-007` vs `AB-07`), units (`crore` vs `lakh`), and polarity (`at most` vs `at least`).

PATRAM QA treats **evidence integrity** as a hard gate: every claim resolves to physical page coordinates and verified cell/chart reads, or the server emits exact `{"answer":"not found","citations":[]}`.

## Results (baseline vs. ours)

All figures below come directly from saved local run artifacts under `var/runs/` and [`apps/web/src/data/staticEval.json`](apps/web/src/data/staticEval.json). Measured results are kept strictly separate from unrun benchmarks.

### 1. Retrieval — FinQA Dev & Held-Out Test (Pooled BM25, retrieval only)

| Split | Questions / Pages / Records | Baseline (`row`) complete@5 | Ours (`header_row`) complete@5 | Paired Δ (95% CI) | Page@5 (row → header_row) | Recall@1 & MRR |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **FinQA dev** (`a847fb7e…`) | 883 / 299 / 9,177 | 270 (`30.58%`) | **347 (`39.30%`)** | **+8.72 pp** `[6.39, 11.18]` (97 families) | `80.86%` → **`81.54%`** | Not logged* |
| **FinQA test** (`831dbfb2…`, one-time) | 1,147 / 380 / 11,865 | 329 (`28.68%`) | **458 (`39.93%`)** | **+11.25 pp** `[8.79, 13.67]` (100 families) | `80.12%` → **`83.09%`** | Not logged* |

*\*`Recall@1` and `MRR` were not persisted by the frozen FinQA runner (`predictions.jsonl` stores top-5 hit IDs and binary `complete@5` flags only; gold IDs are not stored locally). Per [decision 0007](docs/decisions/0007-held-out-and-scans.md), the one-time held-out test run is never repeated. Both results measure pooled supplied-record **retrieval only**, not end-to-end QA accuracy.*

### 2. Visual QA, Scans, Controls & Transliteration

| Check | Baseline | Ours | Scope & Caveat |
| --- | --- | --- | --- |
| **ChartQA test subset** (seed 42, direct reader) | — | **130 / 200 (`65.0%`)** relaxed ±5% | Human `56/100`, machine `74/100`, `1` abstained, `0` empty. NF4 subset only — **not** an official full-split or BF16 score. |
| **Scanned-table PDFs** (3 generated image-only pages) | Whole-page Tesseract: `0/3` pages retained body tokens | 300 DPI grid + inset cells: **`3/3` bound rows, `4/4` QA checks** | Both native and local NF4 passed (`["42", "58", "91"]` independent crop reads + Gujarat `not found`). Development fixtures; 3rd layout used during diagnosis. |
| **Annual Report PDF control** (native, NF4, isolated adapter) | — | **`3/3`** checks each | Verified single-page `58` (p.3), 2-page delta `16 INR crore` (pp.2–3), exact `not found` (`[]`) for Gujarat. |
| **Docker Compose CPU control** (PG16 + SeaweedFS + Redis + OpenSearch + Celery) | — | **`3/3`** checks | Native reader; `3,759 B` S3 round-trip, OpenSearch `green` (BM25 + 1024-d HNSW k-NN), Celery worker verified `16` chunks. |
| **IndicXlit greedy CPU** (isolated Python 3.10) | — | **`9/10`** exact (`5/5` en→indic, `4/5` indic→en) | Across `hi/bn/ta/te/mr`; reverse Hindi produced `bhaarat` for `bharat`. Isolated smoke only — **not** sentence translation. |
| **Latency & memory** (RTX 4050 Laptop `6,141 MiB`) | — | **`2.18s` mean** / `1.67s` median / `3.56s` p95 (ChartQA, n=200, total `436.0s`) | Peak VRAM `5.81–5.82 GB` in `smoke-nf4.json` (`5.91 GB` LoRA smoke). Smoke prompts: `1.47–4.08s`. **`$0` cloud/API spend.** |
| **Test & verification suite** (at `bda3cce`) | — | **44 pytest · 18 challenges · 18 schemas · mypy 127 files · 108 Vitest** | `100` registry IDs bound (`92` active, `8` explicitly disabled per [decision 0006](docs/decisions/0006-remove-non-conforming-india-map.md)). |

## Architecture

```mermaid
flowchart LR
    A["Pages (PDF / Scan)"] --> B["Patram 1.5 7B (NF4)<br/>+ PyMuPDF / 300 DPI Grid OCR"]
    B --> C["Structural Chunks<br/>(Headers + Units + Footnotes)"]
    C --> D["Snapshot Index<br/>(BM25 + Exact Keys + BGE-M3)"]
    D --> E["Retrieve & Expand<br/>(RRF k=60 + Slot Reserve + Rerank)"]
    E --> F["Verify & Answer<br/>(Decimal Math + 300 DPI Re-read)"]
    F --> G["Cited Answer + Box<br/>or Literal not found"]
```

- **Backend & storage:** Python 3.11, FastAPI (`127.0.0.1` loopback), SQLAlchemy 2, SQLite (local default) or PostgreSQL 16, SeaweedFS S3 (`chrislusf/seaweedfs:latest`), Redis 7 / Celery, OpenSearch 2.17.1 (`BM25` + 1024-d HNSW k-NN).
- **Frontend & visuals:** React 19, TypeScript, Vite, PDF.js, D3, ELK, accessible companion data tables, and a 100-view registry (`92` active renderers, `300` JSON fixtures).
- **Guardrails across the pipeline:** bounded streaming uploads (`413` before buffering), PDF magic/encryption/pixel caps & JS warnings, CropBox/folio coordinate normalization, exact-identifier reservation (`AB-007 ≠ AB-07`), subtotal exclusion, independent 300 DPI crop re-read with 400 DPI retry on conflict, hard slot gate before output, single literal `{"answer":"not found","citations":[]}` serializer, translation placeholder/polarity validation with English fallback, shared-SHA-256-safe purge on version deletion, model/revision/adapter/precision readiness check, redacted secret scan (`0` hits), and explicit disabling of non-conforming map views (`79–86`).

## How we use Patram 1.5

- **Pinned checkpoint:** `bharatgenai/Patram1.5-7B` at revision `02bef1fe7f87ee19288aacca852a7314567e3d96` (`7,760,786,896` params, ~15.5 GB BF16, gated — never redistributed).
- **Windows NF4 packing:** repacked into 49 small shards under `var/models/patram-small-shards` to avoid memory-mapping stalls on 16 GiB RAM, running at `5.81–5.82 GB` peak VRAM on an RTX 4050 Laptop GPU.
- **Checkpoint-specific fixes ([decision 0002](docs/decisions/0002-patram15-fused-qkv-and-chat-template.md)):**
  - `chat_template.jinja` forbids a `system` role and requires alternating `user`/`assistant` turns, so the shared preamble is prepended inside `user`.
  - `generation_config.json` defaults to `do_sample: true, temperature: 0.2`; our adapter forces `do_sample=False` for deterministic evaluation.
  - Because Patram emits text/Markdown/HTML/JSON without built-in bounding-box tokens, spans are aligned to native PyMuPDF/OCR word boxes (`geometry_provider="alignment"`) — boxes are never fabricated.
  - Token budget enforces `28,672` max input + `4,096` output reserve (`32,768` total) and rejects truncation.
- **Fine-tuning (smoke verified only — NOT promoted):** `Patram15Attention` uses a fused `qkv_proj = nn.Linear(4096, 12288)` where standard PEFT `["q_proj", "v_proj"]` matches zero parameters. `training/train.py` targets `model.language_model.layers.*.self_attn.qkv_proj` with a verified Q/V-only slice mask zeroing the K-slice (`4096:8192`) of LoRA `B` and its gradients while freezing the vision encoder, projector, embeddings, and output head. Our executed `training-smoke` run used **4 generated examples, 2 optimizer steps, NF4, seed 42** (losses `1.799 → 1.724 → 1.789`, peak VRAM `5.91 GB`, reload `3/3` passed) purely to verify optimizer/mask/reload wiring. The full BF16 recipe (`r=16, α=32, dropout=0.05, lr=5e-5`, 6,000 dual-reviewed examples) is specified in [`docs/06-training.md`](docs/06-training.md) and **not yet run**.

## Quick start (requirements, install, run)

**Requirements:** Windows 11 / Linux, Python 3.11 (`uv`), Node 22 or 24 (`npm`), optional CUDA GPU (`≥6 GiB` VRAM for local NF4; `48–80 GB` for BF16 training), Hugging Face access to gated `bharatgenai/Patram1.5-7B` (for model mode; native PDF mode runs without model weights).

```powershell
# 1. Install Python dependencies (match CUDA 12.8 on Windows)
uv sync --locked --extra dev --extra model --extra nf4 --extra media
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
$env:PYTHONPATH = "$PWD"
uv pip install --python .venv\Scripts\python.exe --index-url https://download.pytorch.org/whl/cu128 --reinstall-package torch --reinstall-package torchvision torch==2.10.0 torchvision==0.25.0

# 2. Build the frontend
npm ci
npm run build

# 3. Download & pack pinned Patram 1.5 weights (requires approved HF login) + demo PDF
python -m scripts.download_models
python -m scripts.reshard
python -m scripts.seed_public_demo

# 4. Launch local server (Patram 1.5 NF4 on http://127.0.0.1:8000/)
.\scripts\start.ps1
# Or native PDF control mode without GPU weights:
# .\scripts\start.ps1 -Native
```

Check readiness in a second terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/v1/health/ready
```

For full Docker backing-service verification (`postgres`, `redis`, `opensearch`, `s3`, `api`, `worker`, `web`), see [`docs/operations.md`](docs/operations.md).

## Add your own documents and ask questions

1. Open `http://127.0.0.1:8000/app` (or start with `.\scripts\start.ps1 -Native` for CPU-only testing).
2. Create a collection and upload an English PDF (e.g. `var/datasets/demo/Annual_Report_Demo.pdf`). Uploads stream directly to content-addressed storage with size/signature/page validation.
3. Ask a question in English or code-mixed Hinglish — for example:
   - `"What was Punjab revenue in FY2025?"` → `58 INR crore` (cites page 3)
   - `"Punjab ka revenue FY2024 se FY2025 tak kitna badha?"` → `16 INR crore` (cites pages 2 and 3)
   - `"What was Gujarat revenue in FY2026?"` → `{"answer":"not found","citations":[]}`
4. Click any citation chip to open the highlighted page box, inspect the **300 DPI crop** drawer, toggle the **ViewPicker** across eligible data visuals (`92` active styles), or review the accessible companion data table.

You can also use the CLI once installed:

```powershell
uv run patram-qa ingest --collection annual --input var/datasets/demo --wait
uv run patram-qa ask --collection annual --question "What was Punjab revenue in FY2025?"
```

## Reproduce the results (one command, expected output)

**Distinction:** The one-command check below runs the **offline deterministic verification suite** (tests, contracts, challenge fixtures, visual registry). Reproducing model and dataset results requires separate commands because `Patram 1.5` weights, `FinQA`, and `ChartQA` cannot be redistributed in Git and the one-time held-out FinQA test split is locked against reruns ([decision 0007](docs/decisions/0007-held-out-and-scans.md)).

### Offline verification (one command)

```powershell
python -m pytest --basetemp var/test-run --junitxml=var/runs/regression.xml; if ($LASTEXITCODE -eq 0) { patram-qa release verify }
```

Expected output (matching `docs/build-log.md` at `bda3cce`):
- `pytest`: **44 passed** (covering unit, contract, integration, adversarial, and challenge groups `C01–C18`; 1 FastAPI TestClient deprecation warning)
- `patram-qa release verify`: exit `0` — **100** registered view IDs (`92` active, `8` disabled), **300** fixture JSON files, **18** challenge groups, zero skipped/failed tests in `regression.xml`

### Exact per-result reproduction commands

| Artifact / Result | Command (after placing pinned weights / dataset) | Expected result |
| --- | --- | --- |
| **FinQA dev retrieval** (`a847fb7e…`) | `patram-qa evaluate` *(needs `var/datasets/finqa-dev.json`)* | `row` `270/883` (`30.58%`) · `header_row` `347/883` (`39.30%`), `+8.72 pp` |
| **ChartQA NF4 subset** (`efcf3133…`) | `python -m evaluation.chart_sample --precision nf4` *(needs `var/datasets/chartqa-test.parquet`)* | `56/100` human · `74/100` machine · `130/200` (`65.0%`) relaxed ±5% |
| **Scan recovery** (3 generated pages) | `python -m evaluation.scan_check` *(with `tesserocr` + `var/models/eng.traineddata`; set `PATRAM_READER=local` for NF4)* | `baseline_tokens: false` (`0/3`) → `bound_rows: true` (`3/3`), `4/4` QA checks |
| **Official Indian-doc smoke** (4 images) | `python -m scripts.model_smoke --precision nf4 --root var/models/patram-small-shards` | Writes `var/runs/smoke-nf4.json` (`uidai-form.png`, `budget-glance.png`, `budget-pie-2025-26.png`, `lab-report.png`) |
| **PDF control checks** (native / NF4) | `python -m scripts.check_reader --reader native` · `--reader local` | `3/3` (`58` p.3, `16` pp.2–3, literal `not found`) |
| **IndicXlit greedy smoke** | `python scripts/check_xlit.py` *(isolated Python 3.10 env)* | `9/10` exact (`5/5` en→indic, `4/5` indic→en) |

*(Note: `FinQA` held-out test confirmation `var/runs/finqa-test/scores.json` is intentionally locked via `started.json` so test data is never tuned or repeated.)*

For full frontend checks, Docker verification, and setup details, see [`docs/operations.md`](docs/operations.md) and [`Makefile`](Makefile):

```powershell
ruff check packages apps training evaluation scripts tests
mypy packages/core/src apps/api apps/worker apps/model training evaluation
patram-qa contracts generate --check
npm run typecheck; npm run test; npm run build
```

*(Expected: Ruff clean, mypy passing on `127` files, `18` contracts matched, `108` Vitest tests passing, clean Vite build.)*

## Evaluation (dataset, metrics, ablation)

- **Datasets used:**
  - **FinQA dev** (`883` questions, `299` pages, `9,177` supplied records, SHA-256 `a847fb7e…`) — pooled supplied-record retrieval.
  - **FinQA held-out test** (`czyssrs/FinQA` rev `0f16e286…`, `1,147` questions, `380` pages, `11,865` supplied records, SHA-256 `831dbfb2…`, predictions SHA-256 `4cb8c340…`) — one-time confirmation, frozen baseline commit `363cb0a`.
  - **ChartQA test subset** (`HuggingFaceM4/ChartQA` rev `b605b6e0…`, seeded sample `100` human + `100` machine, seed `42`, manifest SHA-256 `efcf3133…`) — direct Patram NF4, official relaxed numeric matcher (±5% or `<1e-9` for zero).
  - **Generated scan fixtures** (`3` axis-aligned ruled image-only pages) & **Annual Report Demo PDF** (`3` pages) — engineering controls only.
  - **IndicXlit isolated test** (`5` en→indic + `5` indic→en words, rev `e7049fe7…`, greedy CPU) — spelling smoke only.
- **Metrics:** `complete@5` (all gold evidence IDs inside top 5), `page@5`, paired issuer-clustered bootstrap (`10,000` resamples, seed `42`), ChartQA relaxed accuracy, exact JSON abstention contract, latency/VRAM. (`Recall@1` and `MRR` were not logged in the frozen FinQA runner.)

### Format Ablation (Measured on FinQA Dev + Held-Out Test)

| Projection format | Dev complete@5 (883) | Test complete@5 (1,147) | Test page@5 | Note |
| --- | ---: | ---: | ---: | --- |
| Bare `row` (baseline) | `30.58%` (270) | `28.68%` (329) | `80.12%` | Missing table header semantics |
| Raw `html` | `31.37%` (277) | `30.43%` (349) | `78.03%` | Tag noise degrades BM25 ranking |
| **`header_row`** | **`39.30%` (347)** | **`39.93%` (458)** | **`83.09%`** | `+11.25 pp` vs bare `row` |
| **`markdown`** | **`39.30%` (347)** | **`39.93%` (458)** | **`83.09%`** | Ties `header_row` |
| **`json`** | **`39.30%` (347)** | **`39.93%` (458)** | **`83.09%`** | Ties `header_row` |

### Other Ablation Dimensions (Status)

| Dimension | Implemented | Quantitative Benchmark Status |
| --- | --- | --- |
| **Chunking** (structural row/table/parent-dependency) | Yes (`C01`, `C05`, `C06`) | Not yet ablated quantitatively across window sizes |
| **Search method** (BM25 + exact keys + `BAAI/bge-m3` dense + RRF `k=60`) | Yes (OpenSearch `green`, BGE BF16 smoke) | Not yet ablated quantitatively (CPU BGE is slow; lexical/hashed is default) |
| **Reranking** (`BAAI/bge-reranker-v2-m3`, top 40 → expand 12, page-support off) | Yes | Not yet ablated quantitatively |

## Failures and limits

Full ledger in [`docs/limitations.md`](docs/limitations.md) and direct answers to reviewer questions (hardware, time, approval constraints, workarounds, and roadmap) in [`docs/review-faq.md`](docs/review-faq.md). Key open release boundaries:
- **Retrieval vs. Patram scope:** The `+11.25 pp` FinQA gain measures pooled BM25 retrieval over supplied text — **not** Patram VLM end-to-end QA. While `page@5` reached `83.09%`, `complete@5` is `39.93%` (`43.16 pp` gap from missing sibling/narrative records when running without parent expansion, dense search, or reranking).
- **Patram's role in the NF4 profile:** On born-digital PDFs, PyMuPDF provides real text/box coordinates (`geometry_provider="alignment"`), and on image-only scans, `scan_regions()` uses an explicitly tagged `tesseract_grid` fallback (`3` generated axis-aligned ruled tables). Patram still runs on every claim (`read_value`/`verify`/`quote`) in `pipeline.py`, and was evaluated directly on raw ChartQA images plus 4 BharatGen Indian-document images (`uidai-form.png`, `budget-glance.png`, `budget-pie-2025-26.png`, `lab-report.png`).
- **Gated translation:** `ai4bharat/indictrans2-en-indic-*` and `indic-en-*` (both 1B and `dist-200M`) returned **HTTP 403 Forbidden**. No neural sentence translation is verified; IndicXlit (`9/10` greedy, reverse Hindi `bhaarat` vs `bharat`) ran isolated in Python 3.10 only. Runtime defaults to safe English fallback (`used_english_fallback=True`).
- **NF4 chart reading & missing baseline:** `130/200` on ChartQA subset has no same-sample BF16 or competing VLM baseline yet; `budget-pie-2025-26.png` output truncated to `24 [पै. पै.]` at `max_crops=2` in smoke testing.
- **No promoted fine-tuned model:** only a 4-example NF4 synthetic smoke test ran. No independently reviewed 6,000-example dataset or 48–80 GB BF16 run exists.
- **Outstanding benchmarks & uncalibrated gate:** `Recall@1`/`MRR`, bulk indexing throughput, full FinQA/DocVQA/MP-DocVQA QA runs, a public Indian multi-document benchmark (FinQA is US filings), chunking/dense/reranker ablations, unseen real-world scans, and the 3,240-query blind multilingual panel remain outstanding. `CalibratorArtifact` (`reasoning/gate.py`) stays `certified=False` pending a `300+/300+` audit pool; deterministic hard slot gates currently enforce `"not found"`.
- **Auth & hosting:** the local FastAPI API binds to `127.0.0.1` without auth or rate limiting; Cloudflare Workers serves the static frontend only.
- **Disabled geo views & git history:** non-conforming Natural Earth `india_admin1_ne10m.json` was removed from `HEAD` and the live bundle ([decision 0006](docs/decisions/0006-remove-non-conforming-india-map.md)), disabling views `79–84` (maps) and `85–86` (placeholder cartogram/isopleth). Note that the removed file remains in earlier git history commits (`71d9047`, `8c7edc5`); history was not rewritten without owner approval.
- **Earlier media:** `artifacts/public/submission/patram-walkthrough.mp4` and `report.pdf` predate the December held-out test and UI redesign.

## Next steps

1. **BF16 visual parity:** run the exact frozen 200-item ChartQA manifest and 4 example images on a 24 GB BF16 GPU to separate NF4 quantization loss from base VLM errors, and tune `max_crops` on dense charts.
2. **Complete retrieval & QA ablations:** persist `Recall@1`, `MRR`, and indexing throughput; benchmark chunking, BM25 vs `bge-m3` dense vs hybrid, and `bge-reranker-v2-m3` on dev splits.
3. **Indic translation & blind evaluation:** obtain access to distilled `IndicTrans2` (`200M` CPU), wire slot-verified translation + IndicXlit, and run fluent-speaker evaluation across the 3,240-query blind panel.
4. **Maps, auth & BF16 LoRA:** add official India boundary GeoJSON (`79–84`), real cartogram/isopleth algorithms (`85–86`), API authentication/rate limiting before any public backend hosting, and a dual-reviewed 6,000-example corpus for BF16 LoRA training.

## Data and licences

- **This repository:** [Apache License 2.0](LICENSE) (see also [NOTICE](NOTICE)).
- **Models (not redistributed in Git):**
  - `bharatgenai/Patram1.5-7B` — Apache 2.0 (gated; requires owner acceptance).
  - `BAAI/bge-m3` & `BAAI/bge-reranker-v2-m3` — MIT.
  - `Qwen/Qwen2.5-7B-Instruct` — Apache 2.0 (optional planner, unverified in serving).
  - `ai4bharat/indictrans2-*` — MIT (gated, HTTP 403).
  - `ai4bharat/IndicXlit` — isolated Python 3.10 check only (not bundled).
- **Datasets (local only, never redistributed in Git or public assets):** FinQA (`czyssrs/FinQA`), ChartQA (`HuggingFaceM4/ChartQA`). Only aggregate metrics are published.
- **Libraries & infra:** PyMuPDF (AGPLv3 or commercial — review before redistribution), SeaweedFS (`Apache 2.0`), Tesseract / `tesserocr` (`Apache 2.0`), Noto Fonts (`SIL OFL 1.1`).

## Repository structure

```text
Patram/
  apps/
    api/          FastAPI service, routes, loopback safety, streaming upload & purge
    model/        Patram model server wrapper, token limits & scheduler
    web/          React 19 + TypeScript + Vite workbench, /app/eval, /docs, /about
    worker/       Celery worker & snapshot verification tasks
  packages/
    core/         patram_qa (contracts, ingest, readers, evidence, search, language, reasoning, storage, runtime)
    visuals/      100-view registry (92 active, 8 disabled), D3/ELK renderers, 300 JSON fixtures
  contracts/      Generated OpenAPI, JSON Schema & TypeScript types (18 schemas)
  configs/        Profile YAMLs & pinned model definitions
  evaluation/     FinQA dev/test, ChartQA subset, OCR/scan checks & paired bootstrap
  training/       Patram fused-QKV Q/V-masked LoRA trainer, dedupe, split & promotion gates
  prompts/        Versioned task prompt templates
  scripts/        Launch, download, reshard, smoke checks, Docker verification & release checks
  tests/          Unit, contract, integration, adversarial & challenge tests (C01–C18)
  docs/           Numbered spec guides (01–12), view specs, ADRs (0001–0007), build-log, operations, limitations
  artifacts/      Public submission assets (measurements.json, report.pdf, patram-walkthrough.mp4)
  compose.yaml    Docker backing services (PG16, SeaweedFS S3, Redis 7, OpenSearch 2.17.1)
  wrangler.jsonc  Cloudflare Workers Static Assets config for frontend hosting
```

## Team

- **Creator & maintainer:** [`chauhanaman41`](https://github.com/chauhanaman41) — [github.com/chauhanaman41/patram-qa](https://github.com/chauhanaman41/patram-qa)

---

*Specification guides `01`–`12` are preserved under [`docs/`](docs/); actual runtime evidence is recorded in [`docs/build-log.md`](docs/build-log.md) and [`docs/limitations.md`](docs/limitations.md).*
