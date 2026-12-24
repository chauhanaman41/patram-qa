# Build log · 24 December 2026

## Follow-up validation at bda3cce

This section supersedes the earlier status tables. The working base was 77a45f9, three commits beyond the supplied handoff. No remote history or deployment was changed. See [decision 0007](decisions/0007-held-out-and-scans.md), the [operations runbook](operations.md) and [release boundaries](limitations.md).

|Milestones|Observed result|Evidence and limits|
|---|---|---|
|M1, M12|Docker backing services passed, including real PostgreSQL 16 and SeaweedFS round trip (3,759 bytes), Redis SET/GET, OpenSearch BM25 and k-NN hits. The CPU API, Nginx and worker ran on loopback. A Redis transport version conflict and missing packaging dependency were fixed. The worker verified the same snapshot with 16 chunks without a swap.|scripts.verify_docker_stack and scripts.check_compose_qa produced var/runs/docker-stack.json and compose-qa.json. Native PDF reader. GPU container, distributed ingestion and production failover remain untested.|
|M2–M4, M6|Whole-page OCR missed body tokens on all three generated scans. An inset cell pass recovered every expected row. The initial Patram control abstained for Kerala. Bounding the ink and excluding neighboring cells produced independent reads of 42, 58 and 91, with exact abstention for Gujarat. Both paths passed four checks.|python -m evaluation.scan_check, var/runs/scans-native.json, scans-local-original.json and scans-local.json. The third layout was used during diagnosis. All three are development fixtures.|
|M5|Python 3.10 isolated IndicXlit CPU greedy inference matched 5/5 forward and 4/5 reverse spellings. The Hindi reverse output was bhaarat. Both distilled IndicTrans2 probes were gated.|scripts/check_xlit.py and var/runs/indicxlit.json. Transliteration only. No representative language accuracy claim.|
|M7–M8|The exact recorded demo rejects unrelated questions. The workbench binds requests to selected version IDs, clears evidence when changing collections, and waits for actual upload results. Headless Chrome exercised selection, upload, table, crop, switching, literal abstention and the evaluation screen. The updated native walkthrough contains 204 frames over 51 seconds.|python -m scripts.record with native reader and generated annual report. Tests cover 100 registry IDs, 92 eligible views. IDs 79–86 stay disabled.|
|M9, M11|One owner-authorized FinQA test retrieval confirmation. All 1,147 question IDs unique. Bare rows gave 329 complete top-five hits, headers gave 458. Difference 11.25 percentage points, 95% paired interval 8.79 to 13.67. Verified all five counts against saved predictions without rerunning ranking.|evaluation.run.confirm_finqa. Local var/runs/finqa-test. Predictions SHA-256 4cb8c340a300a2f2f55b9918b7b462e9a21f2fda43903ef1071df3feacdb06e6. No redistribution or reruns.|
|M3, M9, M11|ChartQA NF4 direct reader matched 56/100 human and 74/100 machine references, combined 130/200. One abstention. An allocation failure and later session interruption required resuming from saved prefixes of 20 and 162 rows.|python -m evaluation.chart_sample. Frozen var/runs/chartqa/nf4 manifest, 200 unique predictions and scores. No full ChartQA or BF16 score.|
|M10, M12|The synthetic adapter remains excluded. The independent training corpus, blind panel, official QA comparisons, GPU rental, translation approval and publication are outside this validation.|No cloud spend, license acceptance, public push or deployment.|

The verification commands below passed with 44 Python cases, 18 challenge groups, 18 contract schemas, mypy on 127 files and 108 Vitest tests. Release verification only checks the registry and the supplied regression report. A FastAPI TestClient deprecation warning and a Vite chunk-size warning remain.

## Historical checkpoints

Application checkpoint `d46628f`. Snapshot safety follow-up `2fd687d`. Local only. The earlier delivery report predates these measurements. See [reproduction commands](operations.md), [decision 0004](decisions/0004-local-evidence.md) and [remaining release conditions](limitations.md).

|Milestone|Execution and evidence|Unresolved dependency or scope|
|---|---|---|
|M0|Built the wheel with uv. Extracted d46628f into an isolated directory, ran uv sync --locked --extra dev, npm ci and the test/build commands below. No original virtual environment or model files required for deterministic tests.|External checkpoints stay out of Git.|
|M1|18 schemas and OpenAPI checked. Local storage and an ephemeral PostgreSQL 18 server with Moto S3 passed. Repeated after 2fd687d. Reindex now validates references, writes a new generation, checks persisted rows, rejects stale revisions and retains historical snapshots.|Live production services and database version 16 remain unverified.|
|M2|Ran native extraction and Tesseract on two generated pages. Required tokens were present on 2/2 and 0/2 respectively. See var/runs/ocr.json.|Token presence does not measure binding.|
|M3|Original Patram snapshot ran four image prompts in NF4. Repacked 49 shards for Windows. See var/runs/smoke-nf4.json and check-local-nf4.json.|Large file mapping failed in the original pipeline. One chart response was incomplete. BF16 remains untested.|
|M4|Document geometry, reading order, projection and crop disagreement cases C01–C04 and C08–C09 run in pytest.|Fixtures cannot establish real chart accuracy.|
|M5|C05–C07 and C10–C12 plus live search. Downloaded and verified BGE files. The full-size search models ran with native extraction. Combined Patram and BGE initially hit a Windows memory mapping fault. Smaller BF16 search shards passed all three checks alongside NF4 Patram. See var/runs/check-local-nf4-bge-bf16.json.|Combined CPU search is slow. Default launcher uses lexical and hashed retrieval. IndicTrans2 access denied.|
|M6|C13–C16 plus the PDF checks. The lookup returned 58, the two-page difference 16 and the absent state exactly the missing-answer payload. Added slot drift, missing model, wrong collection and stale snapshot tests.|Independent gate calibration is outstanding.|
|M7|Playwright exercised upload, ask, evidence, view switching and abstention in the compiled React app. Verified HTTP 200 and local NF4 readiness on loopback.|Timed captures exclude load delays.|
|M8|100 registry IDs, 300 JSON fixtures, distinct renderer bindings and 102 visual tests plus two web tests passed.|See map and independent inspection limits.|
|M9|Pooled BM25 on 883 FinQA dev questions and 9,177 supplied records. Header + row reached 347 complete top-five hits versus 270 with bare rows. The gain was 8.72 percentage points with a paired 95% interval of 6.39 to 11.18 points. See var/runs/finqa/scores.json.|Retrieval only. No official QA score.|
|M10|Ran scripts.training_smoke on four generated examples for two optimizer steps. Reloaded the adapter and passed three checks. See var/runs/training-smoke/adapter/run.json and check-local-nf4-adapter.json.|No measured gain. No candidate promotion.|
|M11|C01 through C18 passed in tests/challenges/test_all_challenges.py. The release command checks registry and fixture contents plus a JUnit report for skipped, missing or failed tests.|C17 and C18 test evaluation logic. Human audits and the blind panel have not occurred.|
|M12|[Report](../artifacts/public/submission/report.pdf), [measurements](../artifacts/public/submission/measurements.json) and [51-second captioned recording](../artifacts/public/submission/patram-walkthrough.mp4) created. Both report pages were rendered and inspected. Checked Compose syntax.|Release withheld for independent evaluation, deployment testing, rights and owner approval.|

## Verification commands

Run from the repository root with the local environment active. Use an unused short temporary directory on Windows.

```powershell
ruff check packages apps training evaluation scripts tests
mypy packages/core/src apps/api apps/worker apps/model training evaluation
python -m pytest --basetemp var/test-run --junitxml=var/runs/regression.xml
patram-qa contracts generate --check
patram-qa release verify
npm run typecheck
npm run build
npm test
docker compose --profile full config -q
python -m scripts.check_production
```

The final local run passed Ruff, mypy on 121 source files and all 38 Python tests. The clean dev install also passed 38 tests, contract verification, registry checks, 104 web/visual tests and the web build. FastAPI emitted a TestClient deprecation warning. The combined search check used the repacked tokenizer, which emitted a Transformers regex warning. Serving now reads the original pinned tokenizer directly. Both tokenizer pairs had identical serialized tokenizer definitions and returned identical token IDs for the three questions. No synthetic adapter, benchmark answers or calibration labels were installed in the live application.

## Follow-up verification (Docker, Natural Earth maps, DESIGN.md UI, Cloudflare)

- **Docker backing stack (`var/runs/docker-stack.json`, decision 0005):** Replaced unavailable `minio/minio` tag with `chrislusf/seaweedfs:latest` (Apache 2.0, S3 on container `8333` -> `127.0.0.1:9000`). Parameterized PostgreSQL 16 to `127.0.0.1:5433` (Windows Postgres 18 holds `5432`) and Redis 7 to `127.0.0.1:6380` (verified `SET` in container vs `GET` mismatch on host `6379`, then confirmed `GET` round-trip on `6380`). OpenSearch 2.17.1 returned `cluster_status: "green"`, `bm25_hits: 1`, `knn_hits: 1` (1024-dim HNSW cosine). End-to-end PG16 + SeaweedFS S3 PDF upload (`3,759` bytes), SHA-256 round-trip, and 3 QA checks (`58`, `16`, `not found`) passed. `docker compose --profile full config -q` exited `0`; `api`/`worker`/`web`/`model` images were not built locally because `C:` has only `3.4 GB` free.
- **Natural Earth CC0 boundaries:** Bundled simplified Natural Earth 1:10m Admin-1 India GeoJSON (36 states/UTs, Public Domain / CC0) into `packages/visuals/src/assets/india_admin1_ne10m.json` and wired it into `packages/visuals/src/renderers/geo.ts`.
- **Hugging Face access audit:** `bharatgenai/Patram1.5-7B` downloaded locally; `BAAI/bge-m3`, `BAAI/bge-reranker-v2-m3`, and `Qwen/Qwen2.5-7B-Instruct` returned HTTP `200 OK`; `ai4bharat/indictrans2-en-indic-1B` and `ai4bharat/indictrans2-indic-en-1B` returned **HTTP `403 Forbidden`** (gated); `ai4bharat/IndicXlit` direct `config.json` returned HTTP `404`.
- **API & `DESIGN.md` frontend:** Added `/v1/runs`, `/v1/docs`, `/v1/versions/{id}/pages/{n}/crop` (300 DPI PNG), SPA fallback guarding `/v1/*` 404s, and moved FastAPI Swagger/ReDoc to `/v1/swagger` and `/v1/redoc` so `/docs` serves the 3-column portal. Implemented `/`, `/app`, `/app/eval`, and `/docs` with zero mock/fabricated responses and wired `ViewPicker` to real `/v1/answers/{id}/views` descriptors.
- **Verification proof:**
  - `ruff check packages apps training evaluation scripts tests`: passed (`0` errors)
  - `mypy packages/core/src apps/api apps/worker apps/model training evaluation`: passed (`123` source files)
  - `patram-qa contracts generate --check`: passed (`18` schemas)
  - `python -m pytest --basetemp var/test-run --junitxml=var/runs/regression.xml`: `38 passed, 1 warning` (includes `/crop`, `/v1/runs`, `/v1/docs`, `/v1/does-not-exist` 404)
  - `patram-qa release verify`: passed (`100` views, `18` challenges, `38` regression cases, config digest `531f035e7fdaf18800692e4f4094b6d3facf8a42c9c06a2888c6a1b0bda50b14`)
  - `npm run typecheck && npm run build && npm test`: passed (`102` visual tests + `3` web tests; `dist/assets/index-BeHV1tcu.js 468.86 kB`)
  - Live HTTP smoke test on `127.0.0.1:8099`: `/` `/app` `/app/eval` `/docs` `200 OK`, `/v1/swagger` `200 OK`, `/v1/does-not-exist` `404 OK`, `/v1/runs` `9` files (`blind=False`), `/v1/docs` `16` guides, upload `202` (`3` pages), Hinglish delta `16 INR crore` (`4` citations, `100` view descriptors), 300 DPI crop `200` (`17,542` bytes PNG), absent Gujarat `{"answer": "not found", "citations": []}`
- **Cloudflare hosting:** Deployed `apps/web/dist` to Cloudflare Workers Static Assets (`wrangler.jsonc`, redundant `apps/web/public/_redirects` removed after Cloudflare error `100324`) at `https://patram-qa-web.chauhanaman41.workers.dev` (Version ID `3d5da55b-8d32-49ba-8792-c221abfa318d`). Static frontend only; backend `/v1/` API requires separate hosting.
