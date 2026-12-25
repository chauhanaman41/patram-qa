# Reviewer Inspection FAQ — Constraints, Workarounds & Roadmap

This document directly answers the 12 critical inspection questions raised during review of PATRAM QA. Every answer distinguishes **measured evidence**, **actual resource/hardware/approval constraints**, **engineered workarounds**, and **concrete future work**. No fabricated scores or unverified claims are introduced.

**Shared workstation & resource context:** Single-owner build on Windows 11 with **NVIDIA GeForce RTX 4050 Laptop GPU (`6,141 MiB` VRAM)**, **16 GiB RAM**, **\$0 cloud/GPU rental budget**, **no independent human reviewer pool yet**, and **gated upstream Hugging Face access** (`bharatgenai/Patram1.5-7B` approved; `ai4bharat/indictrans2-*` HTTP `403 Forbidden`).

---

## Serious items

### 1. "Your headline +11.25 points doesn't use Patram — it's keyword search over FinQA's supplied text."

- **Honest status:** Correct. The `+11.25 pp` (`329 → 458 / 1,147`, 95% CI `[8.79, 13.67]`) result in [`evaluation/run.py`](../evaluation/run.py) measures **pooled supplied-record retrieval only**, not Patram VLM reading or end-to-end QA.
- **Why (hardware, dataset & time):** FinQA distributes pre-parsed JSON text and table arrays, not rendered multi-page PDF images. Running Patram 1.5 NF4 on `1,147` test + `883` dev multi-page reports (~`2.18s`/image on a single `6 GiB` laptop GPU, multiplied by pages and crops) is infeasible on laptop hardware without rented GPU compute.
- **Workaround:** Decoupled evaluation honestly into two separate diagnostics:
  1. **Direct Patram 1.5 image benchmarks:** ChartQA 200-item NF4 subset (`130/200`), 4 official BharatGen Indian-document image prompts (`var/runs/smoke-nf4.json`), and independent 300 DPI crop re-reads on 3 scanned pages (`["42", "58", "91"]`).
  2. **Retrieval projection ablation:** FinQA dev (`+8.72 pp`) + one-time held-out test (`+11.25 pp`).
- **Future improvement:** Run Patram 1.5 BF16 end to end on rendered PDF benchmarks (DocVQA, MP-DocVQA, full ChartQA, TAT-QA) on a 24–48 GB GPU so the headline metric covers VLM reading, retrieval, and final answering together.

### 2. "No end-to-end answer accuracy across many documents, which is the core of Track 2."

- **Honest status:** Confirmed. No large-scale multi-document blind QA accuracy score exists yet.
- **Why (resources, reviewers & cost):** Track 2 end-to-end blind evaluation (`docs/09-evaluation.md`, `C18` — 3,240 queries across 180 matched pairs) requires a 24–80 GB GPU host, rights-cleared multi-document corpora, and two independent human reviewers to adjudicate minimal pairs and negative absences. None of those were available on a single-owner zero-budget laptop build.
- **Workaround:** Built and verified the complete multi-document pipeline deterministically (`44` pytest cases, `18` challenge groups `C01–C18`, `18` contract schemas, Docker PG16/SeaweedFS/OpenSearch/Redis/Celery stack), ran 2-page cross-page arithmetic (`FY2024 p.2 + FY2025 p.3 → 16 INR crore`) across native, local NF4, adapter, BGE-BF16, and Compose profiles, and shipped the reproducible evaluation harness (`evaluation/run.py`, `evaluation/chart_sample.py`, `evaluation/bootstrap.py`).
- **Future improvement:** Execute full multi-document QA benchmarks (MP-DocVQA + an Indian public-report corpus) with paired confidence intervals, page citation accuracy, and independently adjudicated `"not found"` slices.

### 3. "No proof that Patram beats plain extraction — on your 3-question control, both scored 3/3."

- **Honest status:** Correct for born-digital text PDFs. On [`Annual_Report_Demo.pdf`](../scripts/check_reader.py), PyMuPDF already reads clean embedded text glyphs, so the 3-question script is a **regression gate**, not a superiority test.
- **Why & where Patram adds clear value:** On image-only/visual inputs, plain PyMuPDF extracts **zero text**, and whole-page Tesseract dropped **3/3** ruled table bodies (`var/runs/scans-native.json`). Patram 1.5 reads pixels directly:
  - ChartQA NF4 subset: **`130/200` (`65.0%`)** on raw chart images where text extraction returns nothing.
  - `uidai-form.png`: correctly reported the **blank Date of Birth field** instead of hallucinating a nearby date (`var/runs/smoke-nf4.json`).
  - `budget-glance.png`: exact table title extraction; `lab-report.png`: clinical normal/abnormal check.
  - `scans-local.json`: independent 300 DPI crop reads verified `["42", "58", "91"]`.
- **Future improvement:** Add a paired **visual-hard comparison** (charts, scanned/skewed forms, merged-header tables, superscript footnotes) comparing PyMuPDF-only vs Tesseract-only vs Patram 1.5 BF16 (+ NF4) on identical unseen PDFs.

### 4. "Patram looks secondary in the pipeline (PyMuPDF reads born-digital text; Tesseract grid reads scans)."

- **Honest status:** Partially true for the **6 GiB NF4 laptop profile** — by explicit engineering tradeoff, not omission. Exact call sites in [`packages/core/src/patram_qa/pipeline.py`](../packages/core/src/patram_qa/pipeline.py):
  - **Page parsing (`L132–136`, `L171–174`):** `_visual_regions()` calls `patram_reader.read("page")` in BF16 and falls back to full-page Patram `"transcribe"` in NF4.
  - **Mandatory claim verification (`L191–228`, `L927–932`):** `_verify_image()` invokes Patram **on every claim** (`"read_value"` on a 300 DPI crop in NF4; `"verify"` overview+detail JSON in BF16). A Patram mismatch blocks the answer.
  - **Grounded quote lookups (`L236–305`, `L964–965`):** `_quote_answer()` invokes Patram **twice** (overview page `"quote"` + 300 DPI crop `"quote"`).
  - **Why PyMuPDF stays in the loop:** Per [`docs/01-product.md`](01-product.md), native PyMuPDF serves as an independent coordinate/alignment provider (`geometry_provider="alignment"`) because Patram 1.5 emits text/Markdown/HTML/JSON without built-in bounding-box tokens ([decision 0002](decisions/0002-patram15-fused-qkv-and-chat-template.md)).
  - **Why Tesseract grid (`L525`) exists:** On image-only pages in 4-bit NF4 on 6 GiB VRAM, whole-page transcription can lose exact table alignment. `scan_regions()` recovers cell geometry **with explicit `tesseract_grid` warning metadata** (`verifier_revision="scan_grid_v1"`) and **still requires Patram `read_value` crop verification** before emitting values.
- **Future improvement:** On a 24–48 GB BF16 host, promote Patram `"page"` layout extraction and overview+detail `"verify"` as the default primary path across all pages, keeping PyMuPDF/OCR strictly for independent cross-checking and box alignment.

### 5. "Reproduction is weak — the 'one command' runs tests, not your results."

- **Honest status:** Fair criticism. Running `pytest` + `patram-qa release verify` validates contracts, challenge tests (`C01–C18`), and the 100-view registry — it does **not** regenerate FinQA, ChartQA, scan, or smoke numbers.
- **Why:** Reproducing every artifact requires (a) gated Hugging Face weights (`bharatgenai/Patram1.5-7B`, cannot be redistributed), (b) third-party datasets (`FinQA`, `ChartQA`, cannot be redistributed), (c) ~7+ minutes of GPU inference (`436.0s` for ChartQA NF4), and (d) locking the one-time held-out FinQA test split against repeated runs ([decision 0007](decisions/0007-held-out-and-scans.md)).
- **Workaround:** [`README.md`](../README.md#reproduce-the-results-one-command-expected-output) and [`docs/operations.md`](operations.md) now list the **exact individual command and SHA-256 input pin** for every published result (offline verification, FinQA dev, ChartQA NF4, scan checks, official image smoke, PDF controls, and IndicXlit) — clearly separating deterministic tests from model/dataset runs.
- **Future improvement:** Add a `patram-qa reproduce --profile <offline|finqa-dev|scans|chartqa-nf4>` runner that verifies SHA-256 pins and prints automated diffs against `apps/web/src/data/staticEval.json`.

---

## Major items

### 6. "The retrieval gain looks basic: you added table headers to rows."

- **Honest status:** Conceptually simple — intentionally tested first as a controlled scientific baseline before adding complex models.
- **Why it matters:** On held-out FinQA (`n=1,147`, 100 issuer families, 10,000 paired bootstrap resamples), repeating header semantics beat **both** bare rows (`+11.25 pp`, CI `[8.79, 13.67]`) **and** verbose raw `html` (`39.93%` vs `30.43%`, **`+9.50 pp`**), while `header_row`, `markdown`, and `json` tied identically at `39.93%`. That isolates **header semantics vs. markup noise** cleanly.
- **Future improvement:** Treat `header_row` (`39.93%`) as the floor to beat — measure incremental paired deltas from table summaries, dense `BAAI/bge-m3`, hybrid RRF, and `bge-reranker-v2-m3` on top of it.

### 7. "Absolute retrieval is low — ~60% of questions still miss some evidence in the top 5."

- **Honest status:** True (`458/1,147 = 39.93%` complete@5 means `60.07%` miss at least one gold record in top-5).
- **Important diagnostic gap:** **`page@5` is `83.09%`** vs **`complete@5` of `39.93%`** — a **`43.16 pp` gap**. That means pure BM25 over all `11,865` pooled records (380 pages, no document/company filter) usually finds the **right page**, but misses companion narrative or sibling rows required for FinQA's multi-record calculations.
- **Why it stayed low here:** The FinQA diagnostic intentionally ran bare `BM25Index` **without** document scoping, **without** `search/expand.py` parent/sibling expansion, **without** CPU `bge-m3` dense vectors (slow alongside NF4 on laptop CPU), and **without** `bge-reranker-v2-m3`.
- **Future improvement:** Measure the exact uplift on `complete@5`, `Recall@1/5/10`, and `MRR` from (1) same-page parent/table expansion, (2) issuer/document metadata filters, (3) `bge-m3` + hybrid RRF (`k=60`), and (4) `bge-reranker-v2-m3`.

### 8. "ChartQA 65% has no baseline."

- **Honest status:** Confirmed. `130/200` has no same-sample comparison model yet.
- **Why (hardware & zero-budget rule):** A 6 GiB laptop GPU cannot hold 15.5 GB BF16 Patram or a competing 7B+ BF16 VLM; renting a 24 GB GPU required cost approval. We deliberately refused to paste numbers from external papers as a "baseline" because `max_crops=2`, prompt text, and 200-item sampling differ.
- **Workaround:** Froze exact sample indices (`seed=42`, `100` human + `100` machine), prompt, dataset SHA-256 (`efcf3133…`), and matcher in `var/runs/chartqa/nf4/manifest.json` so future runs are **paired item-by-item**.
- **Future improvement:** Run (a) Patram 1.5 BF16 (`max_crops=2` and higher `max_crops`), (b) Tesseract OCR + text LLM baseline, and (c) an open competing VLM on the exact frozen manifest (plus full split on a 24–48 GB GPU).

### 9. "Judges test on unfamiliar documents; scan recovery was checked on only 3 generated tables."

- **Honest status:** Confirmed. `evaluation/scan_check.py` covers 3 clean, axis-aligned, ruled synthetic tables, and the 3rd layout was used during diagnosis.
- **Why (rights & time):** No rights-cleared real-world scanned Indian document evaluation set was curated in this build cycle.
- **Workaround:** `scan_regions()` fails closed — rejecting incomplete lines, empty cells, or ambiguous separators and attaching explicit `tesseract_grid` warning tags instead of silently claiming universal OCR accuracy.
- **Future improvement:** Build a rights-cleared blind pack of 30–50 real unseen scans (skewed, noisy, borderless, merged cells, rotated, stamps, small footnotes) and compare Patram BF16 vs Tesseract vs dedicated layout/OCR engines.

### 10. "Indian-language support is mostly unproven (IndicTrans2 returned 403), yet the problem statement mentions Indian languages."

- **Honest status:** Confirmed — Indic support is **partial/glossary-based today**, and neural sentence translation is **blocked by upstream access approval**, not omitted design.
- **Why (external approval blocker):** Both `ai4bharat/indictrans2-*-1B` and `ai4bharat/indictrans2-*-dist-200M` returned **HTTP `403 Forbidden`** (gated Hugging Face terms; `AGENTS.md` forbids accepting licenses without owner approval). Official `IndicXlit` depends on Fairseq, which fails on Python 3.11+.
- **Workaround:**
  - Implemented and tested slot-protection, morphology, glossary, and drift-checking guardrails (`C10–C12`), plus live Hinglish queries (`"Punjab ka revenue FY2024 se FY2025 tak kitna badha?"` → `16 INR crore`).
  - Verified `IndicXlit` in an isolated **Python 3.10** environment (`var/runs/indicxlit.json`: `9/10` exact across `hi/bn/ta/te/mr`, reverse Hindi `bhaarat` vs `bharat`).
  - Default runtime fails safely to verified English (`used_english_fallback=True`) rather than emitting unverified translations.
- **Future improvement:** After owner approval of `ai4bharat/indictrans2-*-dist-200M`, run CPU distilled translation with placeholder verification and fluent-speaker pass/fail testing across all 9 language forms; remove any failing language from UI claims.

### 11. "No demonstrated Indian user or document set — FinQA is US company filings."

- **Honest status:** Confirmed for the retrieval benchmark (FinQA is US SEC filings) and demo PDF (synthetic Indian-unit annual report with `INR crore`, `Punjab`, `Kerala`, `Gujarat`, and Hinglish queries).
- **What IS Indian-context today:** All 4 BharatGen official example images tested in `var/runs/smoke-nf4.json` are real Indian-document assets from `bharatgenai/Patram1.5-7B`:
  - `uidai-form.png` (Indian Aadhaar/UIDAI form — correctly detected blank DOB)
  - `budget-glance.png` (Indian Union Budget at a Glance — exact title)
  - `budget-pie-2025-26.png` (Indian Union Budget 2025–26 pie chart — surfaced NF4 truncation `24 [पै. पै.]`)
  - `lab-report.png` (diagnostic lab report)
- **Why no public Indian multi-doc benchmark yet:** Public Indian filings (RBI reports, Union Budget PDFs, SEBI disclosures, state budgets) require rights review and manual question/box annotation.
- **Future improvement:** Curate a public-domain Indian multi-document pack (Union Budget, RBI, PIB, state budgets) with English + Indic/code-mixed QA pairs and cell-level provenance.

### 12. "Search, chunking and reranking choices aren't compared, and there's no calibration of 'not found'."

- **Honest status:** Confirmed. All components exist in code (`search/chunk.py`, `lexical.py`, `dense.py`, `fusion.py`, `rerank.py`, `expand.py`, and [`reasoning/gate.py`](../packages/core/src/patram_qa/reasoning/gate.py)), but the quantitative ablation grid and certified calibration pool have not been run yet.
- **Why (hardware, time & scientific discipline):**
  - Running `bge-m3` + `bge-reranker-v2-m3` across multiple chunk/search arms is slow on laptop CPU alongside NF4 Patram without rented GPU compute.
  - `CalibratorArtifact` (`reasoning/gate.py`) implements logistic + PAV isotonic calibration with a one-sided 95% Wilson upper false-answer bound, and **deliberately stays `certified=False`** rather than shipping an arbitrary threshold without an independent `300+ / 300+` audit pool (`docs/09-evaluation.md`).
- **Workaround:** Verified live BGE-BF16 search integration (`var/runs/check-local-nf4-bge-bf16.json`, `3/3`), OpenSearch `green` BM25 + 1024-d HNSW k-NN (`var/runs/docker-stack.json`), and calibrator unit/challenge behavior (`C14`, `C18`). At runtime, **deterministic hard gates** (`reasoning/verify.py`: entity, period, metric, unit, footnote, exact code, crop agreement) enforce `"not found"` instead of an uncalibrated similarity score.
- **Future improvement:** Run a controlled dev-split ablation table (chunking × BM25 vs `bge-m3` vs hybrid RRF × reranker ON/OFF) logging `Recall@1/5/10`, `MRR`, and `complete@5`, and calibrate `CalibratorArtifact` on an independent `300+` positive / `300+` negative audit pool.
