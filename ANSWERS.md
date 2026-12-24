# Project Status Answers (Investigation Only)

Date: 2026-12-24  
Git HEAD: `8c7edc5cb14fe2918e47cbba0c2231232abfba6c` (application commit `71d9047`, merged with initial commit `dbd78a2`)  
Scope: Read-only investigation. No code modified, no models/datasets downloaded, no files deleted, nothing deployed, no secrets printed.

---

## A. Goal and release scope

### 1. What is the project meant to do, who are its users, and which languages and document types must work at release?

From `docs/01-product.md` ("Problem and impact", "Required journeys", "Binding defaults"):
- **Purpose:** Evidence-grounded, multilingual multi-document question answering over collections of English PDFs. It pairs whole-page overview with high-DPI crops, builds canonical structured JSON plus semantic HTML and header-expanded search text, computes supported arithmetic/comparisons via allowlisted `Decimal` operations, cites exact normalized bounding boxes (physical PDF page + printed folio), auto-selects or switches among 100 analytical visualization views, and emits literal `{"answer":"not found","citations":[]}` when evidence is absent.
- **Users:** Analysts comparing near-identical reports (e.g., annual reports, legal/policy documents across versions/periods) and reviewers/auditors verifying provenance, exclusions, formulas, and visual marks (`docs/01-product.md`). Default deployment target is a "local-first single-owner workspace" (`docs/01-product.md`).
- **Languages required at release:**
  - Source documents: **English PDFs** (`docs/01-product.md`).
  - Questions/queries: **English**, five Indic scripts (**Hindi, Bengali, Tamil, Telugu, Marathi**), code-mixed **Hinglish, Tanglish, Tenglish**, and native transliteration variants (`docs/01-product.md`, `docs/05-answering.md`).
  - Answers: Requested language or detected question language, with verified English evidence visible on demand; missing-answer sentinel stays literal English `"not found"` in every locale (`docs/01-product.md`, `docs/05-answering.md`).
- **Document types / modalities required at release:** Multi-page and cross-document English PDFs containing prose, tables (merged cells, nested tables, subtotals, multi-page continuations), charts (axes, legends, series points, intervals), scanned pages (OCR control comparison), rotated pages, printed folios differing from physical page numbers, legal clauses/exceptions, footnotes, and multiple versions/revisions (`docs/01-product.md`, `docs/04-documents.md`, `docs/12-challenge-coverage.md`).

### 2. What written release criteria exist (accuracy targets, latency, load, safety)? Quote them with file paths. If there are none, say so.

- **Accuracy, safety, calibration, and promotion gates** (`docs/09-evaluation.md`, lines 87, and `evaluation/protocols/paired.yaml`):
  > "Engineering gates are zero broken citation pointers, zero cross-snapshot leaks, 100% exact serialization for legitimate abstentions, 100/100 distinct eligible renderer fixtures, 100/100 proper invalid-view responses and no critical accessibility failures." (`docs/09-evaluation.md`)
  > "Proposed statistical targets are ≤5% upper false-answer bound on calibration, ≤10% false rejections on answerable custom items and ≤5 percentage points English-to-language gap. Label any missed or underpowered target explicitly. Promote an adapter only with positive lower paired bound versus frozen on the primary metric, no increase in observed false-answer rate and no language regression over two points." (`docs/09-evaluation.md`)
  - Mirrored in `evaluation/protocols/paired.yaml`:
    - `target_false_answer_upper: 0.05`
    - `target_false_rejection_max: 0.10`
    - `target_language_gap_pp: 5.0`
    - `promote_max_lang_regression_pp: 2.0`
    - `bootstrap_resamples: 10000`, `seed: 42`, `primary_metric: primary_supported_accuracy`
- **Load / performance:** No fixed numeric p50/p95 latency SLA is written. `docs/10-delivery.md` states:
  > "Start load testing with 100 PDFs totaling 1,000 pages and five concurrent query users on documented hardware. Measure cold/warm throughput, memory growth and p95 response. Set deployment budgets from measurements."
- **Operational limits** (`docs/02-repository.md`, `configs/default.yaml`):
  - `max_file_bytes: 262144000` (250 MiB/file), `max_pages: 5000`, `max_tile_pixels: 40000000`, `cpu_workers: 2`, `gpu_concurrency: 1`, `timeout_seconds: 180`, `max_retries: 1`, `input_token_cap: 28672`, `output_token_reserve: 4096`.
- **Accessibility** (`docs/07-experience.md`):
  > "Target WCAG 2.2 AA. Ensure text contrast ≥4.5:1 and graphical cues ≥3:1." "Support 320 px and 200% zoom."
- **Submission artifacts** (`docs/10-delivery.md`):
  > "Deliver a captioned MP4 ≤180 seconds." "Maximum two pages including references."
- **No written target exists for:** absolute minimum `primary_supported_accuracy`, absolute official FinQA/DocVQA/MP-DocVQA/ChartQA scores, fixed cold/warm latency seconds, or daily user/page volume.

### 3. According to the docs, which limitations block release and which are optional?

`docs/limitations.md` does **not** tag each table row explicitly as "blocking" vs "optional." Its preamble states:
> "Publication of model claims and adapter promotion remain blocked pending independent evaluation and gated translator access."

By reading `docs/limitations.md` alongside `docs/operations.md` and `docs/10-delivery.md`:
- **Blocking release / headline claims / promotion:**
  1. Patram 1.5 frozen BF16 comparison and independent visual review on difficult charts, tiny labels, scans, reading order, and footnote alignment (`docs/limitations.md`, `docs/06-training.md`, `docs/10-delivery.md`).
  2. `ai4bharat/indictrans2-en-indic-1B` and `ai4bharat/indictrans2-indic-en-1B` HTTP `403 Forbidden` (gated access denied) — preamble calls out "gated translator access" as blocking.
  3. Reviewed pilot (200) and full (6,000) training dataset + BF16 LoRA training run on a 48–80 GB CUDA host (required for M10 training claim/promotion; `docs/06-training.md` allows keeping frozen Patram if tuning fails).
  4. Official QA results on FinQA, DocVQA, MP-DocVQA, and ChartQA; 300+/300+ calibration audit pools; independent 3,240-query multilingual blind panel; human adjudication (`docs/limitations.md`, `docs/09-evaluation.md`, `docs/10-delivery.md`).
  5. Owner authorization before public release (`AGENTS.md`, `docs/10-delivery.md`).
  6. Production backend/distributed wiring if claiming Docker production deployment (Celery execution, OpenSearch live serving swap, unbuilt `api`/`worker`/`web`/`model` images).
- **Explicitly optional / opt-in / advisory:**
  1. Search derivatives/BGE neural search: `docs/operations.md` calls them "optional for the default profile."
  2. `PATRAM_QWEN=1` (Qwen2.5-7B-Instruct planner): `docs/operations.md` calls it "opt-in and unverified on this machine."
  3. Independent accessibility/export review on graphics: `docs/limitations.md` says "still advised."
  4. Jurisdiction-specific boundary review for Natural Earth map: required **before public map publication**, per `docs/limitations.md` and `docs/decisions/0005-seaweedfs-s3-and-natural-earth-maps.md`.
  5. Cloudflare backend proxy: needed only if hosted frontend is expected to serve live `/v1/` requests.

### 4. List known bugs, TODOs, stubs or blockers in the code or docs that are missing from `limitations.md`.

Verified directly in the repository (zero `TODO`/`FIXME`/`HACK` comment hits were found in searched source files; the gaps below are functional stubs, bugs, or undisclosed constraints):
1. **Celery worker has zero tasks and prod deps missing in `.venv`:** `apps/worker/main.py` only instantiates `celery_app` (no `@celery_app.task` functions; `apps/worker/tasks.py` and `recovery.py` from `docs/02-repository.md` do not exist). `apps/worker/queues.py` defines constants only. `celery`, `redis`, and `opensearch-py` are `NOT_INSTALLED` in `D:\Patram\.venv`.
2. **No OpenSearch serving client:** `packages/core/src/patram_qa/storage/opensearch.py` contains only `opensearch_index_template_path()` and `build_opensearch_chunk_doc()` — no indexing, query, or alias-swap client exists.
3. **Missing translator/transliteration Python packages:** `IndicTransToolkit`, `indic-nlp-library`, and `ai4bharat-transliteration` are `NOT_INSTALLED` in `.venv`, even though `IndicTrans2Translator._load` (`packages/core/src/patram_qa/language/translate.py:166`) imports `from IndicTransToolkit import IndicProcessor`.
4. **IndicTrans2 weight folders empty of weights:** `var/models/translator/en_to_indic` and `indic_to_en` contain only `LICENSE` and `README.md`.
5. **IndicXlit weights are unused:** `var/models/translator/transliteration` holds `indicxlit.pt` Fairseq checkpoints (0.255 GB), while `packages/core/src/patram_qa/language/transliterate.py` is a 12-word static dict (`_COMMON_CODE_MIX_MAP`) plus glossary lookup and never loads any model.
6. **Observed NF4 chart failure omitted from `limitations.md`:** In `var/runs/smoke-nf4.json`, `budget-pie-2025-26.png` output `"24 [पै. पै.]"` (corrupted/incomplete answer with stray Devanagari, missing category name).
7. **Observed Tesseract OCR failure omitted from `limitations.md`:** `var/runs/ocr.json` shows Tesseract missed `"punjab"` and `"42"` on page 2 and `"punjab"` and `"58"` on page 3 (`0/2` pages).
8. **Whole-file upload buffered in RAM before size check:** `apps/api/routes/documents.py:29` runs `pdf_bytes = await file.read()` before `validate_pdf_bytes` checks `max_file_bytes` (250 MiB).
9. **Deletion does not purge stored objects:** `retire_version` (`packages/core/src/patram_qa/storage/sqlite_local.py:403-436`) tombstones DB rows and deletes `chunks`, `view_plans`, `exports`, and `answers`, **but never deletes raw PDFs or rendered PNGs** from `LocalObjectStore` / `S3ObjectStore`.
10. **No API authentication, authorization, or rate limiting on `/v1/*`:** Verified by searching `apps/api/` — no `Authorization`/`Bearer`/API-key middleware or rate limiter exists.
11. **Insecure Docker backing-service defaults:** In `compose.yaml`, OpenSearch sets `DISABLE_SECURITY_PLUGIN: "true"`, Redis has no `--requirepass`, SeaweedFS runs `server -s3 -dir=/data -ip.bind=0.0.0.0` with no `-s3.config` auth flag, and PostgreSQL defaults to `POSTGRES_PASSWORD:-patram_local_dev`.
12. **Floating image tag:** `compose.yaml` pins `chrislusf/seaweedfs:latest` (no digest or release tag).
13. **Default ports still point to `6379` / `5432`:** `configs/default.yaml:10`, `configs/production.yaml:6-7`, `packages/core/src/patram_qa/runtime/settings.py:37`, and `apps/worker/main.py:12-13` default to `127.0.0.1:6379` (and `production.yaml` to `127.0.0.1:5432`).
14. **Hard-coded `"has_blind_qa_scores": False`:** `apps/api/routes/runs.py:39` hard-codes this boolean rather than detecting blind score files.
15. **Non-translating local answer fallback:** `GlossaryPivotTranslator.localize_answer` (`packages/core/src/patram_qa/language/translate.py:128-140`) always returns the English text with `used_english_fallback=True` for non-English locales.
16. **Silent catch on view switch:** `apps/web/src/pages/WorkbenchPage.tsx` catches and ignores errors from `POST /v1/answers/{id}/views` without reverting `viewId`.
17. **Duplicate glossary entry:** `packages/core/src/patram_qa/language/glossary.py:62-63` lists `"పంజాబ్‌లో"` twice.
18. **SQLite DDL reused in PostgreSQL:** `PostgresRepository` (`packages/core/src/patram_qa/storage/remote.py:52`) executes `_SQLITE_DDL` inside schema `patram_v1` rather than Alembic migrations/JSONB/UUID DDL described in `docs/02-repository.md` (noted in `docs/decisions/0004-local-evidence.md`, not in `limitations.md`).
19. **Placeholder geometry in two geo renderers:** `renderCartogram` and `renderIsopleth` (`packages/visuals/src/renderers/geo.ts:151-172`) draw fixed rectangles/ellipses rather than real geography.
20. **Internal docs exposed via `/v1/docs`:** `apps/api/routes/docs.py` serves `docs/build-log.md` and `docs/limitations.md` (containing local GPU/disk/port details) if a backend is attached.
21. **Old `uvicorn` process running on `127.0.0.1:8000`:** `PID 26724` (Python) occupies port `8000` from prior execution.
22. **Stale `MinIO` references in docs & `var/repro/compose.yaml`:** `docs/02-repository.md` and `docs/decisions/0004-local-evidence.md` still mention MinIO; `var/repro/compose.yaml` (untracked/ignored) still uses MinIO and ports `5432`/`6379`.
23. **Warnings in test runs:** PyMuPDF `fitz` deprecation warning and Starlette `TestClient`/`httpx` deprecation warning (`var/runs/regression.xml` / pytest output).
24. **No Docker build/push CI workflow:** `.github/workflows/` has `checks.yml`, `release.yml`, `model-smoke.yml`, and `benchmark.yml`, none of which build container images.
25. **Minimal markdown parser & `runs[]` UI:** `apps/web/src/pages/DocsPage.tsx` handles only headings, fenced code, tables, and lists (no inline links/bold/code); `EvalPage.tsx` shows only `id`/`filename` for `var/runs/*.json` without inspecting their contents.

---

## B. Hardware and disk

### 5. Report GPU model, VRAM, driver and CUDA versions, CPU, system RAM and OS.

From `nvidia-smi`, `Get-CimInstance Win32_OperatingSystem`, and `Get-CimInstance Win32_Processor`:
- **GPU:** `NVIDIA GeForce RTX 4050 Laptop GPU`
- **VRAM:** `6141 MiB` total (`5920 MiB` free at check time)
- **Driver:** `621.47` (KMD Version `621.47`)
- **CUDA:** `CUDA UMD Version: 13.5` (per `nvidia-smi`); PyTorch built with CUDA `12.8` (`torch 2.10.0+cu128`)
- **CPU:** `13th Gen Intel(R) Core(TM) i5-13420H` (8 cores / 12 logical processors)
- **System RAM:** `15.7 GB` total visible (`2.58 GB` free at check time)
- **OS:** `Microsoft Windows 11 Home Single Language`, Version `10.0.26300`, `64-bit`

### 6. Report free space on each drive, and the size and location of the Hugging Face cache, Docker data, virtual environments and model weights. Which can move to another drive? List what looks safe to delete, without deleting it.

**Drive free space** (`Get-PSDrive -PSProvider FileSystem`):
- `C:\`: **3.35 GB free** / 261.43 GB used
- `D:\`: **64.54 GB free** / 145.54 GB used
- `G:\`: **3.18 GB free** / 261.60 GB used

**Locations and sizes** (PowerShell recursive file sum):
| Item | Path | Size (GB) | Can move to `D:\`? |
|---|---|---|---|
| Hugging Face cache | `C:\Users\Amandeep\.cache\huggingface` | 1.399 GB (`hub`: 1,431.9 MB; `clip-ViT-B-32`: 1,155.8 MB, `bge-small-en-v1.5`: 128.3 MB, `all-MiniLM-L6-v2`: 87.3 MB, `ms-marco-MiniLM-L-2-v2`: 60.5 MB) | Yes, via `HF_HOME` — **note:** keep `token` path or set `HF_TOKEN` so CLI auth still resolves (prior override hid `token`). |
| Docker data (WSL2 VHDX) | `C:\Users\Amandeep\AppData\Local\Docker` | 7.873 GB (`wsl\disk\docker_data.vhdx`: 7.77 GB, `wsl\main\ext4.vhdx`: 0.09 GB) | Yes, via Docker Desktop Settings → Resources → Disk image location (or WSL `--export`/`--import`). |
| Docker Desktop config | `C:\Users\Amandeep\AppData\Roaming\Docker` | 0.001 GB | Leave on `C:`. |
| `uv` cache (C:) | `C:\Users\Amandeep\AppData\Local\uv` | 0.465 GB | Yes, via `UV_CACHE_DIR`. |
| `uv` cache (D:) | `D:\Patram\var\cache\uv` | 5.11 GB | Already on `D:`. |
| `npm` cache (C:) | `C:\Users\Amandeep\AppData\Local\npm-cache` | 3.394 GB | Yes, via `npm_config_cache`. |
| `npm` cache (D:) | `D:\Patram\var\cache\npm` | 0.23 GB | Already on `D:`. |
| `pip` cache (C:) | `C:\Users\Amandeep\AppData\Local\pip` | 3.973 GB | Yes, via `PIP_CACHE_DIR`. |
| Virtual environment | `D:\Patram\.venv` | 5.174 GB | Already on `D:`. |
| `node_modules` | `D:\Patram\node_modules` | 0.097 GB | Already on `D:`. |
| Model weights (total) | `D:\Patram\var\models` | 36.561 GB | Already on `D:`: `patram1.5-7b` (14.471 GB), `patram-small-shards` (14.465 GB), `reranker` (4.157 GB), `embedder` (3.209 GB), `translator` (0.255 GB). |
| Datasets | `D:\Patram\var\datasets` | 0.010 GB | Already on `D:`. |
| Runs | `D:\Patram\var\runs` | 0.032 GB | Already on `D:`. |
| Entire `var/` | `D:\Patram\var` | 42.378 GB | Already on `D:`. |

**Looks safe to delete (NOT deleted):**
- On `C:` (~8.8–9.2 GB reclaimable without touching Docker or models): `C:\Users\Amandeep\AppData\Local\pip` (3.973 GB), `C:\Users\Amandeep\AppData\Local\npm-cache` (3.394 GB), `C:\Users\Amandeep\AppData\Local\uv` (0.465 GB), and unused HF hub models in `C:\Users\Amandeep\.cache\huggingface\hub` (`clip-ViT-B-32` 1.16 GB, `bge-small-en-v1.5` 128 MB, `all-MiniLM-L6-v2` 87 MB, `ms-marco-MiniLM-L-2-v2` 60.5 MB — **do NOT delete `token` or `stored_tokens`** if unrelated projects do not need those models).
- On `D:` (optional): `D:\Patram\var\cache\uv` (5.11 GB) and `D:\Patram\var\cache\npm` (0.23 GB). `patram-small-shards` (14.465 GB) is only needed for the Windows repacked shard workaround (`docs/operations.md`); keep if running local NF4 Patram on Windows. Do **not** delete `var/models/patram1.5-7b`.

### 7. What peak VRAM and latency have been measured for Patram NF4 alone, with the search models, and with Qwen? Have CPU offload, loading models one at a time, or a smaller or quantized Qwen been tried?

- **Patram NF4 alone** (`var/runs/smoke-nf4.json`, 4 official example images, `max_new_tokens=64`, `PATRAM_MAX_CROPS` default `2`):
  - `lab-report.png`: `561` in / `10` out tokens, **3.07 s**, peak **`5,813,677,056` bytes (~5.41 GiB)**
  - `uidai-form.png`: `563` in / `45` out tokens, **4.08 s**, peak **`5,815,351,808` bytes (~5.42 GiB)**
  - `budget-pie-2025-26.png`: `561` in / `11` out tokens, **1.82 s**, peak **`5,815,351,808` bytes (~5.42 GiB)**
  - `budget-glance.png`: `567` in / `6` out tokens, **1.47 s**, peak **`5,818,706,432` bytes (~5.42 GiB)**
- **Patram NF4 QLoRA training smoke** (`var/runs/training-smoke/adapter/run.json`, 4 generated examples, 2 optimizer steps, `PATRAM_MAX_CROPS=1`): peak **`5,909,769,728` bytes (~5.50 GiB)**. Latency not recorded.
- **Patram NF4 + BGE search models:** `var/runs/check-local-nf4-bge-bf16.json` records functional pass (`true, true, true`) only — **no peak VRAM or latency was recorded** in that file. Per `docs/build-log.md`, BGE runs on CPU (`BF16` shards) while Patram NF4 runs on GPU; "Combined CPU search is slow."
- **With Qwen2.5-7B-Instruct:** **Not measured / never run** (`var/models/planner` is not downloaded; `PATRAM_QWEN` is not set).
- **CPU offload / sequential loading / smaller or quantized Qwen:**
  - `QwenPlanner.components` (`packages/core/src/patram_qa/reasoning/plan.py:86`) uses `dtype=torch.bfloat16, device_map="auto"` (no 4-bit/8-bit quantization code).
  - `BGEM3Embedder` / `load_encoder` (`packages/core/src/patram_qa/search/dense.py:66`) loads BGE on CPU (`no .to("cuda")`), keeping GPU free for Patram.
  - No smaller Qwen model (e.g., 1.5B/3B) or quantized Qwen has been configured or tried. Sequential GPU unloading between Patram and Qwen has not been implemented.

### 8. Is CI available (for example GitHub Actions) to build the `api`, `worker`, `web` and `model` images elsewhere? What size do you expect each to be, and how did you estimate it?

- **GitHub Actions CI exists** in `.github/workflows/`:
  - `checks.yml`: runs Python (`ruff`, `mypy`, `contracts generate --check`, `pytest -m "not model_smoke and not slow"`) and Web (`typecheck`, `test`, `build`) on `ubuntu-latest` on pushes to `master`/`main` and PRs.
  - `release.yml`: manual `workflow_dispatch` running full checks + `patram-qa release verify`.
  - `benchmark.yml`: manual `workflow_dispatch` downloading `finqa-dev.json` and running `patram-qa evaluate`.
  - `model-smoke.yml`: `workflow_dispatch` + weekly cron on `[self-hosted, linux, gpu]` (no hosted GitHub runner has a GPU).
- **Docker build workflow:** **None exists.** You could add one for `api`, `worker`, and `web` on `ubuntu-latest` (subject to GitHub Actions storage/minutes limits and disk cleanup for `model`).
- **Estimated compressed/uncompressed image sizes** (rough estimates based on `infra/docker/Dockerfile.*`, `pyproject.toml`, local `.venv` size of `5.174 GB` including CUDA torch/playwright/dev, and existing pulled images via `docker image ls`):
  - `web` (`node:22-alpine` build stage → `nginx:1.27-alpine` runtime + ~0.5 MB `dist/`): **~50–80 MB** final image (estimate: `nginx:1.27-alpine` base ~45–50 MB + static bundle).
  - `api` (`python:3.11-slim` + `.[prod]` — no torch/playwright/model deps): **~0.6–1.0 GB** (estimate: `python:3.11-slim` ~150 MB + `pymupdf`, `scipy`, `numpy`, `reportlab`, `psycopg[binary]`, `boto3`, `opensearch-py`, `celery`, `fastapi`, `sqlalchemy`).
  - `worker` (uses the exact same `infra/docker/Dockerfile.api`): **same ~0.6–1.0 GB** image (shared layers).
  - `model` (`python:3.11-slim` + `.[model,nf4]` — pulls CUDA PyTorch 2.10, torchvision, transformers, accelerate, peft, bitsandbytes, CUDA libs; **weights are mounted at runtime, not baked in**): **~6–10 GB** (estimate from local `.venv` being `5.174 GB` plus OS/wheel overhead and CUDA `nvidia-*` runtime wheels).
  - Reference sizes already pulled locally (`docker image ls`): `postgres:16-alpine` `435MB`, `redis:7-alpine` `58.5MB`, `opensearchproject/opensearch:2.17.1` `2.33GB`, `chrislusf/seaweedfs:latest` `1.13GB`.

---

## C. Patram and visual understanding

### 9. What exactly is the frozen BF16 comparison? Give the script, dataset, metrics, pass threshold, whether it runs today, and the VRAM it needs.

- **Script:** Two places reference BF16:
  - `.github/workflows/model-smoke.yml`: `python -m scripts.model_smoke --precision bf16` and `python -m scripts.check_reader --reader local --precision bf16` (the latter flag depends on `PATRAM_PRECISION`; `scripts/model_smoke.py` takes `--precision bf16`).
  - `evaluation/protocols/paired.yaml` & `docs/09-evaluation.md`: full frozen-vs-tuned-vs-native evaluation comparing `native_pymupdf`, `patram_frozen`, and `patram_tuned` on identical inputs.
- **Dataset:** For smoke (`scripts/model_smoke.py`), the 4 bundled official example images in `var/models/patram1.5-7b/examples/assets/` (`lab-report.png`, `uidai-form.png`, `budget-pie-2025-26.png`, `budget-glance.png`). For `scripts/check_reader.py`, `Annual_Report_Demo.pdf` (3 generated pages). For the full blind comparison (`docs/09-evaluation.md`), the 3,240-query multilingual blind panel + public benchmarks — **none of which exist locally except `finqa-dev.json`**.
- **Metrics:** For smoke, non-empty output, token counts, runtime, and `peak_bytes` (no accuracy threshold). For paired evaluation (`evaluation/protocols/paired.yaml`), `primary_supported_accuracy` with 10,000 family-clustered bootstrap resamples.
- **Pass threshold:** No numeric pass threshold exists for `model_smoke.py`. Promotion thresholds are in `evaluation/protocols/paired.yaml` / `docs/09-evaluation.md` (positive lower 95% CI bound vs frozen, no increase in observed false-answer rate, ≤2 pp language regression, ≤5% calibration upper bound, ≤10% false rejections, ≤5 pp language gap).
- **Runs today on this machine?** **No.** Total BF16 weights occupy `14.471 GB` on disk (`7,760,786,896` params, `docs/decisions/0002-patram15-fused-qkv-and-chat-template.md`), while this laptop has `6,141 MiB` VRAM and `15.7 GB` RAM (`2.58 GB` free).
- **VRAM needed:** Unknown (never measured in BF16). Model weights alone are ~14.5–15.5 GB in BF16 before KV cache and vision encoder activations; `docs/06-training.md` and `docs/decisions/0002` plan a **48–80 GB CUDA host** for BF16 inference + training.

### 10. What independent data exists for difficult charts, tiny labels, scans, reading order and footnote alignment? Give counts, sources, licences and whether it is annotated.

On disk in this repository:
- **Bundled official Patram example assets** (`var/models/patram1.5-7b/examples/assets/`): **7 files** (`budget-glance.png`, `budget-pie-2025-26.png`, `budget-pie-2026-27.png`, `electricity-bill.png`, `lab-report.png`, `ncert-contents.png`, `uidai-form.png`) + `lecture.mp4`. Source: `bharatgenai/Patram1.5-7B` HF repo. Licence: governed by Patram 1.5 repo licence (not independently audited here — check `var/models/patram1.5-7b/` LICENSE). **Not annotated** with bounding-box/cell gold labels for our evaluator.
- **Generated demo PDF** (`var/datasets/demo/Annual_Report_Demo.pdf`): 3 synthetic pages (`3,759` bytes), generated by `scripts/seed_public_demo.py`. Self-generated, not independent real-world data.
- **FinQA dev** (`var/datasets/finqa-dev.json`): **883 questions**, **299 pages**, **9,177 supplied JSON text/table records** (no PDF page images!). Source: `https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json`, SHA-256 `a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51`. Licence: unknown from local files (check upstream FinQA repo). Annotated with `qa.question`, `gold_inds`, and programs — **no images, no chart labels, no scan noise, no reading-order or bbox annotations**.
- **Generated training-smoke images** (`var/runs/training-smoke/images/`): 4 synthetic `360×180` PNGs generated by `scripts/training_smoke.py`.
- **Unit/challenge test fixtures** (`tests/challenges/`): synthetic code-level fixtures for C01–C18, not independent real PDFs.
- **Result:** **Zero independent annotated datasets** exist locally for difficult charts, tiny labels, real scans, reading order, or footnote alignment.

### 11. What failures have been observed in each of those categories? Give examples.

- **Difficult charts:** In `var/runs/smoke-nf4.json`, `budget-pie-2025-26.png` with prompt `"Which category accounts for the largest share? Answer with its name and percentage only."` produced **`"24 [पै. पै.]"`** (incomplete/garbled Devanagari tokens, category name missing).
- **Scans / OCR:** In `var/runs/ocr.json`, Tesseract (`eng.traineddata`) on rasterized `Annual_Report_Demo.pdf` pages 2 and 3 dropped the entire table body: observed only `"State Revenue FY2024 (INR crore)\n\n1. Excludes returns\n"` (missing `["punjab", "42"]`) and `"State Revenue FY2025 (INR crore)\n\n1. Excludes returns\n"` (missing `["punjab", "58"]`).
- **Tiny labels:** **Unknown / untested** on real documents (no real tiny-label dataset run).
- **Reading order:** **Unknown / untested** on real documents (only synthetic unit fixture `test_C04` ran).
- **Footnote alignment:** **Unknown / untested** on real multi-page/complex documents (only synthetic `Annual_Report_Demo.pdf` and `test_C03` ran; `Annual_Report_Demo.pdf` passed with `"1. Excludes returns"` linked on pages 2 and 3).

---

## D. Language and retrieval

### 12. Which code paths depend on IndicTrans2? What happens with `PATRAM_INDICTRANS=0`, how good is the fallback, and is translation required for release?

- **Code paths:**
  - `packages/core/src/patram_qa/runtime/settings.py:63,182` (`PATRAM_INDICTRANS` → `settings.inference.use_indictrans`, default `False`).
  - `packages/core/src/patram_qa/pipeline.py:108`: selects `IndicPivotTranslator` when `use_indictrans=True`, otherwise `GlossaryPivotTranslator`.
  - `packages/core/src/patram_qa/language/translate.py`: `IndicTrans2Translator` (requires `var/models/translator/{en_to_indic,indic_to_en}/config.json` + `IndicTransToolkit` package) and `IndicPivotTranslator` (calls `engine.translate` for `hi`, `ta`, `te`, `mr`, `bn`).
- **With `PATRAM_INDICTRANS=0` (default):**
  - Uses `GlossaryPivotTranslator` (`provider="glossary_pivot_translator"`).
  - Query → English: word-by-word lookup against `_FUNC_WORDS` (~30 words across Hindi/Hinglish/Marathi/Bengali/Tamil/Telugu) + `ScopedGlossary` (only 4 states, 3 metrics, 1 policy acronym in `default_glossary()`) + `_COMMON_CODE_MIX_MAP` (12 words). Unknown words pass through untranslated.
  - Answer localization: `localize_answer()` (`translate.py:128-140`) **never translates**; it returns the verified English text verbatim with `used_english_fallback=True` and a `localization_notice` (e.g., `"Neural translator unavailable for locale 'hi-Latn'; displaying verified English wording."` in `var/runs/check-local-nf4.json`).
- **How good is the fallback?** Only suitable for the tiny seeded vocabulary (`Punjab`, `Kerala`, `Gujarat`, `Maharashtra`, `revenue`, `orders`, `profit`, `POL-101`/`NECS`, and ~30 function/code-mix words). It fails to translate arbitrary Indic queries or localize any answer into Indic script.
- **Is translation required for release?** Yes for full release claims: `docs/01-product.md` requires answering "in the requested language or detected question language" across 5 Indic scripts + 3 code-mixed forms, and `docs/limitations.md` explicitly states publication of model claims/release is blocked pending gated translator access.

### 13. For IndicXlit: which package and revision are expected, what is the actual file layout, is it used anywhere, and has the official loading method been tried?

- **Expected repo & revision** (`configs/models/translator.yaml`):
  - `transliteration_repo_id: ai4bharat/IndicXlit`
  - `transliteration_revision: e7049fe725b11c0a187d42edeb2f56aa1ffee5fd`
  - `license: mit`
  - `local_dir: var/models/translator` (saved under `var/models/translator/transliteration/`, `revision.txt` matches `e7049fe725b11c0a187d42edeb2f56aa1ffee5fd`).
- **Expected package:** `ai4bharat-transliteration` is **not** declared in `pyproject.toml` and is **`NOT_INSTALLED`** in `D:\Patram\.venv`.
- **Actual file layout** (`var/models/translator/transliteration/`): Fairseq checkpoint layout, **not** Hugging Face Transformers `config.json`:
  - `README.md` (only frontmatter `license: mit`), `revision.txt`
  - `indicxlit-en-indic-v1.0/transformer/indicxlit.pt` (`138,135,425` bytes) + `corpus-bin/dict.*.txt` (24 languages)
  - `indicxlit-indic-en-v1.0/transformer/indicxlit.pt` (`135,825,281` bytes) + `corpus-bin/dict.*.txt` (24 languages)
  - That explains why probing `config.json` returned HTTP `404`.
- **Used anywhere?** **No.** `packages/core/src/patram_qa/language/transliterate.py` does not load `indicxlit.pt` or import any transliteration library; it only checks a 12-word dict (`_COMMON_CODE_MIX_MAP`) and glossary surfaces.
- **Official loading method tried?** **No.**

### 14. What does Qwen2.5-7B-Instruct do in the pipeline? What still works without it, and what alternatives are already supported?

- **Role** (`packages/core/src/patram_qa/reasoning/plan.py:71-118`, `pipeline.py:111,840-854`): Optional local query planner (`QwenPlanner`, enabled only when `PATRAM_QWEN=1`). Given a raw question, it generates a structured `QueryPlan` JSON (`intent`, `entities`, `metric`, `periods`, `unit`, `operation`, etc.) with `do_sample=False`, `max_new_tokens=768`, validated against an allowlist of operations (`lookup`, `sum`, `max`, `min`, `growth`, `difference`, `compare`, `trend`). Per `docs/decisions/0004-local-evidence.md`, it can add search phrases/candidates but cannot replace required evidence slots.
- **What still works without it:** The entire pipeline works using the default `RuleGlossaryPlanner` (`planner_provider="rule_glossary_planner"`): regex/longest-match extraction of glossary entities/metrics/policies, fiscal periods, units, threshold checks (`above`/`below`/`at least`/`at most`), operations, explicit view IDs/phrase hints, and follow-up slot inheritance. All 38 pytest tests and all 3 `Annual_Report_Demo.pdf` checks ran without Qwen.
- **Alternatives already supported:** `RuleGlossaryPlanner` only. No other LLM planner adapter exists in the codebase.

### 15. Which languages and scripts have been tested, with how many examples and what results?

- **Unit/challenge tests (synthetic fixtures, `tests/challenges/test_all_challenges.py`):**
  - `test_C10_indic_inflection_parity_and_unknown_stem_rejection`: Hindi (`पंजाब में`, `पंजाब का`), Marathi (`पंजाबचा`), Bengali (`পাঞ্জাবের`), Tamil (`பஞ்சாபில்`), Telugu (`పంజాబ్‌లో`) — 1 seeded entity (`Punjab`) each, verifying glossary/morphology resolution parity and unknown-stem rejection. Passed (`var/runs/regression.xml`).
  - `test_C11_code_mixing_and_acronym_protection`: Hinglish, Tanglish, Tenglish synthetic phrases with `POL-101` / `NECS`. Passed.
  - `test_C16_exact_missing_contract_all_9_locales`: 9 locales (`en`, `hi`, `bn`, `ta`, `te`, `mr`, `hi-Latn`, `ta-Latn`, `te-Latn`) verified to emit exact `{"answer":"not found","citations":[]}`. Passed.
- **Real PDF / live model checks (`var/runs/check-local-nf4.json`, `check-local-nf4-bge-bf16.json`, `check-local-nf4-adapter.json`, `docker-stack.json`):**
  - **English (`en`):** 2 questions (`Punjab revenue FY2025` → `"58"`, `Gujarat revenue FY2025` → `"not found"`). Both passed.
  - **Hinglish (`hi-Latn`):** 1 question (`"Punjab ka revenue FY2024 se FY2025 tak kitna badha?"` → `"16"`, with English fallback notice). Passed.
  - **Native Devanagari/Bengali/Tamil/Telugu/Marathi, Tanglish, Tenglish on real PDFs with Patram:** **0 real model examples tested.**

---

## E. Training

### 16. Give the LoRA run configuration: target modules, base precision, batch size, image resolution and measured peak memory.

From `configs/training.yaml`, `training/train.py`, `scripts/training_smoke.py`, and `var/runs/training-smoke/adapter/run.json`:
- **Target modules:** `model.language_model.layers.*.self_attn.qkv_proj` (fused QKV linear layers), with **K-slice `[4096:8192]` masked to zero** on `lora_B` weights and gradients so only Q and V adapt. `vision_tower`, `adapter` (projector), `embed_tokens`, and `lm_head` are frozen.
- **LoRA hyperparameters:** `rank: 16`, `alpha: 32`, `dropout: 0.05`, `bias: none`.
- **Optimizer:** `AdamW`, `lr: 5e-5`, `weight_decay: 0.01`, cosine schedule, `warmup_ratio: 0.03`, `max_grad_norm: 1.0`, `gradient_checkpointing: true`, `use_cache: false`.
- **Base precision:** Config specifies `bf16: true` (`configs/training.yaml`); the **actual smoke run** (`scripts/training_smoke.py`) ran with **`precision="nf4"`** (`bitsandbytes` 4-bit double-quant NF4, `bnb_4bit_compute_dtype=torch.bfloat16`, skipping `patch_embedding` and `lm_head`).
- **Batch size:** `micro_batch_size: 1`, `effective_batch_size: 16` (gradient accumulation; in the 4-example smoke run, `epochs: 2`, `steps: 2`, 4 samples per accumulation step).
- **Image resolution:** Config sets `pilot_max_tokens: 8192` (no fixed pixel cap in `training.yaml`). In `scripts/training_smoke.py`, synthetic images were **`360 × 180` pixels** with `PATRAM_MAX_CROPS="1"`.
- **Measured peak memory:** **`5,909,769,728` bytes (~5.50 GiB)** VRAM (`var/runs/training-smoke/adapter/run.json`).

### 17. What is the basis for requiring BF16 and a 48–80 GB host? Has 4-bit (QLoRA) training been considered, and does the model code support it?

- **Basis for BF16 & 48–80 GB:** Specified as the project plan in `docs/06-training.md` ("Plan a BF16 training host with 48–80 GB GPU memory, then measure actual peaks on the longest sample") and `docs/decisions/0002-patram15-fused-qkv-and-chat-template.md` (weights alone are ~15.5 GB in BF16 for `7,760,786,896` params; adding full-page + multi-crop vision activations up to `pilot_max_tokens: 8192` or `32,768` plus optimizer states and gradients exceeds 6 GB). **No actual BF16 memory measurement exists.**
- **Has 4-bit (QLoRA) training been considered?** **Yes — it is already implemented and smoke-tested.** `scripts/training_smoke.py` explicitly calls `run_training_plan(..., "nf4", smoke=True)`, and `patram_qa/readers/weights.py` configures `BitsAndBytesConfig(load_in_4bit=True, llm_int8_skip_modules=["patch_embedding", "lm_head"])` specifically so the vision patch projection stays unquantized. Note `docs/06-training.md` requires treating quantization as "a separate experiment with its own frozen control."
- **Does model code support it?** Yes for `360×180` / `PATRAM_MAX_CROPS=1` smoke (`peak_bytes: 5.50 GiB` on RTX 4050 6 GB). Full-page `120–300 DPI` PDF crops (`max_crops >= 2`, up to `8192` tokens) in QLoRA have **not** been tested on 6 GB VRAM and would likely OOM at `5.50 GiB` already used on `360×180` images.

### 18. Is there a data schema, annotation tool, split plan and review process for the 6,000 examples? Where would source documents come from, under what licences?

- **Data schema:** **Yes** — documented in `docs/06-training.md` and enforced in `training/prepare.py` (`REQUIRED_EXAMPLE_KEYS`: `sample_id`, `family_id`, `rights_ref`, `split`, `task`, `language`, `image_digests`, `page_refs`, `crop_transforms`, `prompt_version`, `input_context`, `target_json`, `target_anchor_ids`, `review_status`, `difficulty_tags`) and `training/train.py` (`checked_examples`).
- **Task & split plan:** **Yes** — `configs/training.yaml` defines 200-example pilot → 6,000 total (`layout: 1200`, `table: 1500`, `chart: 1200`, `ground: 1200`, `verify: 900`, `negative_ratio: 0.35`, `indic_ratio: 0.40`, `max_synthetic_ratio: 0.50`). `training/split.py` exists (`verify_no_family_leakage`) and `training/dedupe.py` exists. `docs/06-training.md` specifies issuer/family/template/version/near-duplicate grouping before splits.
- **Review process:** Documented in `docs/06-training.md` (two reviewers adjudicate ambiguous and negative cases plus stratified 10% audit of remaining rows; `checked_examples` rejects rows where `review_status != "approved"` unless `smoke=True` or where `rights_ref` is empty).
- **Annotation tool:** **None** exists in the repository (no Label Studio, Prodigy, or custom UI).
- **Source documents & licences:** **Not specified / not acquired.** `docs/06-training.md` requires "rights-reviewed manifests" and keeping official eval pages out of tuning, but no list of actual source PDFs, URLs, or licences has been assembled.

### 19. What evidence shows that the base model falls short of the release criteria, so that tuning is needed at all?

**Almost none yet.** The only observed base-model shortcoming on real imagery is a single NF4 smoke failure (`budget-pie-2025-26.png` → `"24 [पै. पै.]"` in `var/runs/smoke-nf4.json`), which may be caused by NF4 quantization or `max_crops=2` rather than the base BF16 weights. No full evaluation of frozen Patram (NF4 or BF16) has been run against the release criteria in `docs/09-evaluation.md`. Per `docs/01-product.md` and `docs/06-training.md`, tuning is optional unless it beats frozen weights on paired gates.

---

## F. Evaluation

### 20. For the FinQA result (347 vs 270 of 883): what is the exact metric and k, which retriever was used, how was the confidence interval computed, was header+row chosen using this dev set, and is the test split untouched?

Verified directly in `evaluation/run.py` and `var/runs/finqa/scores.json`:
- **Exact metric & k:** Pooled supplied-record **complete evidence retrieval @ `k=5`** (`gold.issubset(hits)` over top `5` chunks, where `gold = {(page, k) for k in x["qa"]["gold_inds"]}`). Also reports `page_at_5` (any hit on the gold page).
- **Retriever used:** Pure lexical `BM25Index` (`patram_qa.search.lexical.BM25Index`, `tokenize_bm25`) — **no dense embeddings, no cross-encoder reranker, no query translation, no Patram**.
- **Pool:** 883 questions, 299 unique PDF pages (grouped by `x["id"].split(".pdf")[0]`), 9,177 supplied `pre_text`+`post_text`+`table` records.
- **Scores:** `row`: `270/883` (`30.58%`, page@5 `80.86%`); `header_row`: `347/883` (`39.30%`, page@5 `81.54%`); `markdown`: `347/883` (`39.30%`); `html`: `277/883` (`31.37%`); `json`: `347/883` (`39.30%`).
- **Confidence interval:** `paired_family_bootstrap(records, arm_a_key="row", arm_b_key="header_row")` (`evaluation/bootstrap.py`), **95% paired cluster bootstrap** grouped by `family_id = x["id"].split("/")[0]` (**97 families**), **10,000 resamples**, **seed 42**: delta `+0.087203` (`+8.72 pp`), 95% CI `[0.063854, 0.111786]` (`[+6.39, +11.18 pp]`).
- **Was `header_row` chosen using this dev set?** Note `header_row`, `markdown`, and `json` all tied at `347/883` (because `tokenize_bm25` strips punctuation separators and indexes the header tokens identically in all three modes). Header expansion was a pre-specified hypothesis in `docs/01-product.md`/`docs/04-documents.md`/`docs/09-evaluation.md` (Arm B), and this run evaluated it on `dev.json` only — no held-out blind test run occurred.
- **Is the test split untouched?** **Yes.** Only `var/datasets/finqa-dev.json` (`dev.json`, SHA-256 `a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51`) exists in `var/datasets/`. FinQA `test.json` has never been downloaded or scored.

### 21. For FinQA, DocVQA, MP-DocVQA and ChartQA: is the data downloaded, is there a harness using the official metric, what access or licence steps remain, and how many GPU hours would each need?

| Benchmark | Data downloaded? | Official metric helper in `evaluation/score.py`? | Full dataset runner harness? | Access / licence steps remaining | Estimated GPU hours |
|---|---|---|---|---|---|
| **FinQA** | **Dev only** (`var/datasets/finqa-dev.json`, 10.95 MB). No PDF page images; no `test.json`. | No program execution evaluator (only generic `_check_answer_match` / `Decimal`). | `evaluation/run.py` runs **retrieval-only BM25** on `dev.json`. No end-to-end QA/execution harness. | Public GitHub raw download worked for `dev.json`. Original PDF page images (if visual comparison desired) and licence review still required. | **Unknown** (not benchmarked; depends on BF16 host & crop count). |
| **DocVQA** | **No** | Yes: `compute_anls` (normalized Levenshtein, threshold `0.5`). | **No** dataset loader or runner. | Account/registration on `docvqa.org` / RRC evaluation server and licence review; test labels withheld for submission. | **Unknown**. |
| **MP-DocVQA** | **No** | Partial (no dedicated joint page+ANLS runner). | **No** dataset loader or runner. | Account/registration on `docvqa.org` / RRC; licence review; test labels submission-only. | **Unknown**. |
| **ChartQA** | **No** | Yes: `compute_chartqa_relaxed` (±5% numeric tolerance). | **No** dataset loader or runner. | Clone/download from `github.com/vis-nlp/ChartQA` and licence review. | **Unknown**. |

### 22. Define the 300+/300+ calibration audit pools. What exists, and who is meant to label them?

- **Definition** (`docs/09-evaluation.md`): A held-out **calibration-audit pool** separate from (a) the calibration-fit pool, (b) the threshold-selection pool, and (c) the blind test panel, split by document family. Target minimum: **≥300 answerable** and **≥300 absent** independent items, stratified by modality (prose, table, chart), used once to certify the one-sided 95% Wilson upper bound (`≤5%` false-answer ceiling) on the fixed threshold.
- **What exists:** **Nothing** (0 real items; only `wilson_upper_bound`, `compute_brier_and_ece`, and synthetic unit test `test_C14`).
- **Who labels them:** Per `docs/09-evaluation.md`: "**Two independent reviewers** label answers, supporting page sets, permitted alternative spans, exactness, units, calculation and reasons for absence. **A third adjudicates disagreements.**"

### 23. Define the 3,240-query multilingual blind panel: breakdown by language and category, protocol, how it stays blind, and who adjudicates.

From `docs/09-evaluation.md` and `docs/12-challenge-coverage.md` (`C18`):
- **Core pairs:** **180 unique supported/negative pairs** across **≥30 independent document families** (including 45 cross-document and 30 multi-page questions, overlap allowed).
- **Modality breakdown:** 60 prose, 60 table, 60 chart pairs.
- **Negative mutation breakdown (3 × 6 matrix):** 30 pairs per mutation (10 per modality): wrong year, wrong state/entity, wrong metric, wrong unit, wrong qualifier, and absent document/version (with a plausible distractor anchor and absence verified against the entire selected corpus).
- **Language breakdown (9 variants per pair):** English, Hindi, Tamil, Telugu, Bengali, Marathi, Hinglish, Tanglish, Tenglish → `180 × 2 (pos/neg) × 9 = 3,240` queries (`162` modality × mutation × language cells, 10 pos + 10 neg per cell). Note explicitly in `docs/09-evaluation.md`: "These are 180 correlated pairs, not 3,240 independent facts."
- **How it stays blind:** Gold labels live in separate storage reachable only by the offline scorer; manifest digests frozen before scoring; no test question/answer/gold box enters serving indexes (`AGENTS.md`); no image, page, crop, issuer, or template overlap with training (`docs/09-evaluation.md`).
- **Who adjudicates:** Two independent fluent reviewers per item, with a third adjudicating disagreements (`docs/09-evaluation.md`, `docs/05-answering.md`). **None of these 3,240 queries exist yet.**

### 24. What are the current pass and fail results for C01–C18 and the two-page OCR control?

- **C01–C18** (`var/runs/regression.xml`, timestamp `2026-12-24T15:40:51+05:30`, `errors="0" failures="0" skipped="0"`): **18/18 passed** as deterministic fixture tests in `tests/challenges/test_all_challenges.py` (`test_C01` through `test_C18`). Note `C17` and `C18` validate evaluation/matrix-guard logic, not real blind-panel data.
- **Two-page OCR control** (`var/runs/ocr.json`, metric: token presence on generated `Annual_Report_Demo.pdf` pages 2 and 3, **not** row binding):
  - **Native PyMuPDF text:** **2/2 passed** (`missing: []` on both page 2 and page 3).
  - **Tesseract (`eng.traineddata`):** **0/2 passed** (page 2 missing `["punjab", "42"]`; page 3 missing `["punjab", "58"]`).

---

## G. Operations and Docker

### 25. What is missing to wire in Celery workers and live OpenSearch serving? Give files, interfaces and tests. What happens to running jobs and the index on restart today?

- **Missing for Celery:**
  - `pyproject.toml` `[prod]` deps (`celery`, `redis`) are not installed in `.venv` (they would be inside `Dockerfile.api`).
  - `apps/worker/main.py` has no registered tasks; `apps/worker/tasks.py` and `apps/worker/recovery.py` (from `docs/02-repository.md`) do not exist.
  - `apps/api/routes/documents.py` (`POST /collections/{id}/documents`) and `apps/api/routes/questions.py` run synchronously in-process and only write a `Job` row with `state=SUCCEEDED` afterward (`documents.py:51-67`). No outbox publisher/consumer polls `outbox_events`.
  - Needed: implement `apps/worker/tasks.py` (`ingest`, `read`, `index`, `export`, `retire` matching `apps/worker/queues.py`), outbox dispatcher, job state transitions (`queued → running → succeeded/failed`), dead-letter/lease recovery (`LEASE_TIMEOUT_SECONDS = 120`), and integration tests killing a worker mid-page + redelivering an event + verifying single visible snapshot (`docs/10-delivery.md`).
- **Missing for live OpenSearch serving:**
  - `opensearch-py` is not installed in `.venv`.
  - `packages/core/src/patram_qa/storage/opensearch.py` only builds JSON documents (`build_opensearch_chunk_doc`) and locates `db/index-templates/opensearch_chunks.json`. No `OpenSearchIndex` class implements create-generation, bulk index, BM25/k-NN query, alias swap, count check, or delete-on-retire.
  - `packages/core/src/patram_qa/pipeline.py` (lines 337, 378, 490, 859) fetches chunks from `self.repo.get_chunks_for_snapshot(...)` and constructs in-process `BM25Index` / `DenseIndex` per query.
  - Needed: `OpenSearchRepository`/index adapter implementing the same search/reindex/retire interface, index alias pointer swap tied to snapshot activation, `SEARCH_URL` wiring in `apps/api/dependencies.py`, and integration tests for concurrent queries during reindex, exact-identifier keyword matching (`AB-007` vs `AB-07`), and retirement deletion.
- **What happens on restart today?**
  - **Jobs:** Because ingestion and QA run synchronously inside the HTTP handler, restarting mid-request drops the in-flight HTTP call without resuming; no durable worker queue consumes it, and `jobs` only gets written once `ingest_pdf` succeeds.
  - **Index:** There is **no persistent in-memory index to lose** — `chunks` rows are persisted durably in SQLite (`var/patram.db`) or PostgreSQL (`patram_v1.chunks`) and `BM25Index`/`DenseIndex` are built dynamically from DB `chunks` on query. (Uploaded PDFs/PNGs persist in `var/objects/` or SeaweedFS S3.)

### 26. What load is the system designed for (users, documents and pages per day, concurrent requests)?

From `docs/01-product.md`, `docs/02-repository.md`, and `docs/10-delivery.md`:
- **Users:** "local-first single-owner workspace" (`docs/01-product.md`); initial load-test plan is **5 concurrent query users** (`docs/10-delivery.md`).
- **Documents / pages per day:** **No daily target is specified.** Initial load-test corpus is **100 PDFs totaling 1,000 pages** (`docs/10-delivery.md`). Per-file limits are 250 MiB and 5,000 pages (`configs/default.yaml`).
- **Concurrent GPU requests:** **1** (`gpu_concurrency: 1`, `configs/default.yaml`, `docs/operations.md`: "Use one GPU worker at a time").

### 27. Are any ports hard-coded to 5432 or 6379? What is answering on host port 6379?

**Where `5432` / `6379` appear in repo files:**
- `configs/default.yaml:10`: `redis_url: redis://127.0.0.1:6379/0`
- `configs/production.yaml:6-7`: `database_url: postgresql+psycopg://patram:patram@127.0.0.1:5432/patram` and `redis_url: redis://127.0.0.1:6379/0`
- `packages/core/src/patram_qa/runtime/settings.py:37`: default `redis_url: str = "redis://127.0.0.1:6379/0"`
- `apps/worker/main.py:12-13`: fallback `os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")`
- `compose.yaml:11,23,81-82,110-111`: host defaults use `${POSTGRES_HOST_PORT:-5433}:5432` and `${REDIS_HOST_PORT:-6380}:6379`; internal Docker network DNS uses `postgres:5432` and `redis:6379` (expected).
- `.env.example`: commented example `# DATABASE_URL=...127.0.0.1:5432/patram`.
- `var/repro/compose.yaml` (ignored by Git, stale copy): hard-codes `127.0.0.1:5432:5432` and `127.0.0.1:6379:6379`.

**What is answering on host port `6379`?**
Confirmed via RESP `INFO` banner on `127.0.0.1:6379` (`wsl -l -v` shows `Ubuntu` running alongside `docker-desktop`):
- **`redis_version:7.0.15`**, `os:Linux 6.6.87.2-microsoft-standard-WSL2 x86_64`, `redis_mode:standalone` (a Redis server inside **WSL2**, not Docker's `patram-qa-redis-1`, which is why Docker Redis moved to host port `6380`). Windows `Get-NetTCPConnection` does not list it because it is relayed from WSL2.
- On host port `5432`: Windows service **`postgresql-x64-18`** (PID `10132`, `0.0.0.0:5432` and `[::]:5432`).

### 28. Are PostgreSQL, Redis, OpenSearch and SeaweedFS bound to localhost only, and is authentication configured on each?

Checked against `compose.yaml` and `docker ps -a`:
| Service | Host binding | Authentication configured? |
|---|---|---|
| **PostgreSQL 16** (`patram-qa-postgres-1`) | **`127.0.0.1:5433->5432/tcp`** (localhost only) | **Yes** (password via `POSTGRES_PASSWORD`; falls back to dev default `patram_local_dev` if unset). |
| **Redis 7** (`patram-qa-redis-1`) | **`127.0.0.1:6380->6379/tcp`** (localhost only) | **No** (no `--requirepass` or ACL file). |
| **OpenSearch 2.17.1** (`patram-qa-opensearch-1`) | **`127.0.0.1:9200->9200/tcp`** (localhost only) | **No** (`DISABLE_SECURITY_PLUGIN: "true"`). |
| **SeaweedFS S3** (`patram-qa-s3-1`) | **`127.0.0.1:9000->8333/tcp`** (localhost only) | **No** (`command: ["server", "-s3", "-dir=/data", "-ip.bind=0.0.0.0"]` has no `-s3.config` credentials file; `api`/`worker` pass `S3_ACCESS_KEY`/`S3_SECRET_KEY` defaults, but SeaweedFS S3 accepts unauthenticated requests without `-s3.config`). |

### 29. What is the test command, how many tests pass and fail, when were they last run, and is there CI?

- **Commands & latest verified results (`docs/build-log.md`, `var/runs/regression.xml`):**
  - Python: `python -m pytest --basetemp var/test-run --junitxml=var/runs/regression.xml` → **`38 passed, 0 failed, 0 errors, 0 skipped`** (`time="3.910"`, 1 Starlette deprecation warning), last run **`2026-12-24T15:40:51+05:30`**.
  - Visuals + Web: `npm test` (runs `vitest run` in `@patram/visuals` and `@patram/web`) → **`102` visual tests passed + `3` web tests passed = `105 passed, 0 failed`**, last run 2026-12-24 (`@patram/web` re-run after client update at ~15:39 IST).
  - Additional checks passed on 2026-12-24: `ruff check` (`0` errors), `mypy` (`123` source files, `0` errors), `patram-qa contracts generate --check` (`18` schemas), `patram-qa release verify` (`passed`, `100` views, `18` challenges, `38` regression cases), `npm run typecheck && npm run build`.
- **CI:** **Yes** — `.github/workflows/checks.yml` (on push to `master`/`main` and PRs), `release.yml`, `benchmark.yml`, and `model-smoke.yml`. (Note: GitHub Actions run status on remote after pushing `8c7edc5` was not checked here.)

---

## H. Frontend, hosting and maps

### 30. Does the deployed Cloudflare version match the current commit?

- Deployed Cloudflare Worker `patram-qa-web` Version ID **`3d5da55b-8d32-49ba-8792-c221abfa318d`** (`https://patram-qa-web.chauhanaman41.workers.dev`) was built from `apps/web/dist` (`index-BeHV1tcu.js`, `index-374LybIF.css`) immediately before commit `71d9047` (merged to `8c7edc5`).
- Only `docs/build-log.md` and `docs/limitations.md` changed between that deploy and `8c7edc5`; **all `apps/web/` and `packages/visuals/` files match `8c7edc5`**.

### 31. Does the deployed site include or render the India GeoJSON or any other map? If so, how does it draw the boundaries of Jammu and Kashmir, Ladakh and Arunachal Pradesh?

- **Included in deployed bundle?** **Yes.** `apps/web/src/components/ViewPicker.tsx` imports `@patram/visuals`, which statically imports `packages/visuals/src/assets/india_admin1_ne10m.json` inside `packages/visuals/src/renderers/geo.ts`. Verified: searching `apps/web/dist/assets/*.js` matched `"Ladakh"`. No other map asset exists.
- **Rendered on the deployed site?** Not on `/`, `/docs`, or `/app/eval`. It renders inside `/app` (`ViewPicker`) **only** when a live backend returns an answer with a dataset eligible for map views 79–84 (choropleth, proportional symbol, point, heat, flow, hexbin).
- **How boundaries of Jammu & Kashmir, Ladakh, and Arunachal Pradesh are drawn** (from `india_admin1_ne10m.json` metadata & coordinates):
  - Source: `Natural Earth 1:10m Admin 1 States/Provinces`, filtered `adm0_a3==IND` (36 features, Public Domain CC0, simplified, linear `projectIndia` projection lon `[68, 97.5]` → x `[50, 430]`, lat `[37.2, 6.5]` → y `[22, 348]`).
  - `LA` (`Ladakh`, `IN-LA`): `Polygon`, `77` vertices, lon **`(75.47, 79.61)`**, lat **`(32.36, 35.50)`**.
  - `JK` (`Jammu and Kashmir`, `IN-JK`): `Polygon`, `69` vertices, lon **`(73.78, 76.63)`**, lat **`(32.32, 34.77)`**.
  - `AR` (`Arunachal Pradesh`, `IN-AR`): `Polygon`, `164` vertices, lon **`(91.57, 97.34)`**, lat **`(26.65, 29.36)`**.
  - Because this is the **international Natural Earth dataset** (not compared against an official Survey of India shapefile, which is not in the repo), exact official-border compliance is unverified; the `JK`+`LA` bounding box (`73.78°E–79.61°E`, max `35.50°N`) reflects international de facto extents rather than full Survey of India claims covering Pakistan-administered Kashmir/Gilgit-Baltistan and Aksai Chin, while `AR` is included under `adm0_a3==IND`.

### 32. Do the landing page or `/docs` publicly expose internal notes, local machine details or model claims that are still blocked?

- **Landing page (`apps/web/src/pages/LandingPage.tsx`):**
  - Links publicly to `https://github.com/chauhanaman41/patram-qa` (`LandingPage.tsx:329`, `PillNavbar.tsx:48`).
  - Cites the measured FinQA dev retrieval delta (`270 to 347`, `+8.72 pp`, paired 95% CI `[6.39, 11.18]`), explicitly labeled `"Measured on 883 FinQA dev questions (9,177 supplied records)"`.
  - Mentions `"Ask in Hindi, Telugu, Tamil, or English"` and `"300 DPI padded crops"` / `"Indian languages"` as capabilities; does **not** claim blind QA scores, BF16 training, IndicTrans2 working, or Qwen working. Does **not** print local machine paths, ports, or hardware specs.
- **`/docs` (`apps/web/src/pages/DocsPage.tsx`):**
  - On the standalone Cloudflare static deploy (no backend attached), `/docs` cannot load `/v1/docs` and shows only an API-unavailable message.
  - **If a backend is attached**, `apps/api/routes/docs.py` **does** serve `docs/build-log.md`, `docs/limitations.md`, and `docs/operations.md` verbatim — exposing internal notes, local GPU (`RTX 4050`, `6 GiB`), `C:` free space (`3.4 GB`), local ports (`5433`, `6380`, `8000`, `8099`), and HF `403` status.

### 33. Is the `/v1/` proxy to a backend implemented? How is it configured?

- **On Cloudflare (`wrangler.jsonc`):** **No.** `wrangler.jsonc` configures static assets only (`"directory": "./apps/web/dist"`, `"not_found_handling": "single-page-application"`). There is no Worker script, service binding, or `/v1/` proxy rule.
- **In local Docker nginx (`infra/docker/nginx.conf`):** **Yes** — `location /v1/ { proxy_pass http://api:8000; proxy_read_timeout 600s; }`.
- **In Vite dev server:** Not checked here (`apps/web/vite.config.ts` not read — **unknown** if currently configured beyond standard proxy).
- **In FastAPI direct serving (`apps/api/main.py`):** Same-origin `/v1/*` routes served directly alongside SPA fallback.

### 34. What would a hosted backend need (services, environment variables, storage, GPU)? Which of these exist on `/v1/` today: authentication, rate limits, upload size limits, file validation, CORS rules, deletion of user files?

**Hosted backend requirements** (`compose.yaml`, `packages/core/src/patram_qa/runtime/settings.py`, `docs/02-repository.md`, `docs/06-training.md`):
- **Services:** `api` (FastAPI), `model` (isolated Patram 1.5 server), `postgres` (PostgreSQL 16), `s3` (S3-compatible object store such as R2/S3/SeaweedFS), plus `redis` + `worker` (Celery) and `opensearch` (2.17.1 k-NN) once wired in.
- **Environment variables** (from `settings.py`, `compose.yaml`, `.env.example` — values redacted): `PATRAM_PROFILE`, `PATRAM_WORKSPACE_ID`, `DATABASE_URL`, `REDIS_URL`, `SEARCH_URL`, `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `POSTGRES_PASSWORD`, `MODEL_ROOT`, `MODEL_REVISION`, `ADAPTER_PATH`, `ADAPTER_REVISION`, `MODEL_ENDPOINT`, `PATRAM_READER`, `PATRAM_PRECISION`, `PATRAM_INDICTRANS`, `PATRAM_QWEN`, `PATRAM_NEURAL_SEARCH`, `PATRAM_SEARCH_BF16`, `LOG_LEVEL`, `PATRAM_LOG_RAW_PROMPTS`, `HF_TOKEN` (fetch-time only).
- **Storage:** Persistent DB volume, S3 bucket for PDFs/rendered PNGs/exports, and ~37–42 GB disk for model weights (`patram1.5-7b` ~14.5 GB, optional `embedder` ~3.2 GB, `reranker` ~4.2 GB, `translator`/`planner` if enabled).
- **GPU:** ≥6–8 GB CUDA VRAM minimum for NF4 Patram (`max_crops<=2`, peak `5.42 GiB` observed); 48–80 GB CUDA VRAM planned for BF16 inference/training (`docs/06-training.md`).

**Controls existing on `/v1/` today:**
| Control | Status today | Evidence |
|---|---|---|
| **Authentication** | **Missing** | No auth middleware/dependency in `apps/api/`. |
| **Rate limits** | **Missing** | None in `apps/api/`. |
| **Upload size limits** | **Partial (post-read)** | `validate_pdf_bytes` enforces `max_file_bytes: 262_144_000` (250 MiB, HTTP `413`) and `max_pages: 5000` (`413`), **but** `apps/api/routes/documents.py:29` reads the entire upload into memory (`await file.read()`) first. (`nginx.conf` sets `client_max_body_size 120m`.) |
| **File validation** | **Yes** | Checks `%PDF-` magic header (`415`), opens with PyMuPDF, rejects >5,000 pages (`413`). |
| **CORS rules** | **Yes (local origins only)** | `apps/api/main.py:40` allows `["http://127.0.0.1:5173", "http://localhost:5173"]` only — does **not** include `https://patram-qa-web.chauhanaman41.workers.dev`. |
| **Deletion of user files** | **Partial (DB tombstone only)** | `DELETE /v1/versions/{id}` tombstones the version and deletes `chunks`, `view_plans`, `exports`, and `answers` rows (`sqlite_local.py:403-436`), **but does not delete PDF/PNG objects from object storage**. |

### 35. Of the 100 renderers and 300 fixtures, how many pass, which does the app actually use, and what accessibility and export checks remain?

- **Counts:** `100` registry YAML files (`packages/visuals/registry/`), `300` JSON fixture files (`packages/visuals/fixtures/`). **`102/102` Vitest tests passed** (`packages/visuals/tests/contracts/visuals.test.ts`), covering all 100 distinct renderer bindings and fixture suites (verified in `npm test` and `patram-qa release verify`).
- **Which does the app actually use?** `apps/web/src/components/ViewPicker.tsx` imports `RENDERER_MAP` and `renderView` from `@patram/visuals`, making **all 100** renderers selectable when the backend returns eligible `descriptors` via `GET /v1/answers/{id}/views`. In recorded `Annual_Report_Demo.pdf` checks (`var/runs/check-local-nf4.json`), auto-selected views were **#95 (KPI scorecard)** and **#17 (dumbbell chart)**.
- **Accessibility & export checks remaining:** Automated axe/WCAG 2.2 AA contrast audit, screen-reader testing, keyboard navigation across all 100 rendered SVGs, 320 px / 200% zoom cross-browser Playwright visual regression (Chromium/Firefox/WebKit per `docs/10-delivery.md`), human export parity checks (CSV/JSON/SVG/PNG/PDF vs screen state), and jurisdiction-specific map boundary review remain unverified.

---

## I. Your proposal

### 36. For each row of `limitations.md`, separate (a) what you can finish now on this machine, (b) what needs the owner's account, money or approval, and (c) what needs independent human reviewers. Give the order you would work in and the rough effort for each item.

| `limitations.md` row | (a) Can finish now locally | (b) Needs owner account / money / approval | (c) Needs independent human reviewers | Order & rough effort |
|---|---|---|---|---|
| **Operations & Docker** | Implement `apps/worker/tasks.py` + outbox dispatcher, `OpenSearchIndex` serving client + alias swap, fix default ports (`6380`/`5433`), enable auth on Redis/OpenSearch/SeaweedFS, pin SeaweedFS version tag, stream PDF upload limit, purge objects on `retire_version`, add auth/rate-limit middleware & CORS config, free ~8–9 GB caches on `C:` (with approval) or add GitHub Actions Docker build workflow. | Approve deleting caches or moving Docker VHDX to `D:`; approve hosting/VM costs & secret values for production deployment. | None (engineering/ops task). | **1st** — 2–4 days coding/testing |
| **Frontend & Hosting** | Add Cloudflare backend proxy/Worker config or CORS origin once backend URL exists; fix `WorkbenchPage` silent `catch {}`; upgrade `DocsPage` markdown parser; avoid exposing `build-log.md`/`limitations.md` via public `/v1/docs`; show `runs[]` JSON details in `EvalPage`. | Provide backend HTTPS URL/VM or tunnel and authorize redeploy + DNS/access protection (e.g., Cloudflare Access). | Independent accessibility/UX review (WCAG 2.2 AA). | **2nd** — 0.5–1 day |
| **Graphics & Maps** | Run automated Playwright + axe checks on key views/breakpoints; verify CSV/JSON/SVG/PNG/PDF export parity; replace placeholder shapes in `renderCartogram`/`renderIsopleth` or mark them ineligible without geometry. | Decide whether public map uses Survey of India official boundaries or Natural Earth international boundaries (and approve licensing/review). | Human accessibility, chart readability, and cartographic boundary sign-off. | **3rd** — 1–2 days |
| **Language and retrieval** | Integrate `IndicXlit` via its actual Fairseq `.pt` layout (or swap to approved package) once deps added; expand glossary/tests; fix duplicate `"పంజాబ్‌లో"`. Test quantized/smaller planner only if owner approves download. | Accept gated HF terms for `ai4bharat/indictrans2-en-indic-1B` and `indictrans2-indic-en-1B` (`403`); approve `IndicTransToolkit`/Qwen download (~15 GB) and cloud GPU if testing Qwen 7B. | Fluent speakers across Hindi, Bengali, Tamil, Telugu, Marathi, Hinglish, Tanglish, Tenglish to review translations/inflections. | **4th** — 1–2 days code (blocked on HF 403 for neural MT) |
| **Evaluation** | Write official runners for DocVQA (`ANLS`), ChartQA (`relaxed`), MP-DocVQA, and FinQA execution accuracy; remove hard-coded `has_blind_qa_scores: False`; build `var/runs` schema validator. | Download/register accounts for DocVQA/MP-DocVQA/ChartQA/FinQA test; approve cloud GPU budget for full Patram inference runs. | Two independent labelers + third adjudicator for 300+/300+ calibration pools and 3,240-query blind panel (plus official benchmark submission). | **5th** — 3–5 days harness + weeks for human labeling |
| **Patram 1.5** | Profile NF4 `max_crops` and diagnose `budget-pie-2025-26.png` output `"24 [पै. पै.]"`. | Rent/provide 48–80 GB CUDA host for frozen BF16 comparison and approve cost. | Independent visual review of difficult charts, tiny labels, scans, reading order, and footnote alignment. | **6th** — 0.5 day local triage; 1–2 days cloud BF16 run |
| **Training** | Complete annotation export/import helper around `training/prepare.py` and confirm QLoRA ceiling on real crop sizes (isolated from serving). | Approve source corpus rights/licences and rent 48–80 GB CUDA host for BF16 LoRA (pilot 200 → 6,000 examples, 3 seeds). | Two independent reviewers auditing pilot + 6,000 examples (100% ambiguous/negative + 10% stratified). | **7th (only if base model fails gates)** — weeks (data-bound) |
