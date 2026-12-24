# 02 · Target repository and runtime

Create the following structure during implementation. Braces enumerate sibling paths. A slash denotes a directory. Generate types from one schema source. Keep the numbered guides and add a user-facing installation section to the README after the commands actually work.

~~~text
Patram/
  AGENTS.md  README.md  LICENSE  NOTICE  SECURITY.md  CONTRIBUTING.md
  .gitignore  .env.example  .python-version  pyproject.toml  uv.lock
  package.json  pnpm-workspace.yaml  pnpm-lock.yaml  compose.yaml  Makefile
  .github/workflows/{checks,model-smoke,benchmark,release}.yml
  docs/{01...12 guides,views/,decisions/,build-log.md,operations.md,limitations.md}
  configs/
    {default,local,benchmark,production}.yaml
    models/{patram,translator,planner,embedder,reranker}.yaml
    {retrieval,calibration,training,visuals,logging}.yaml
  contracts/
    generated/{openapi.json,json-schema/,ts/}
    examples/{requests,responses,errors,events,models,view-plans}/
  apps/
    api/{main,dependencies,errors,middleware}.py
    api/routes/{collections,documents,jobs,questions,answers,sources,views,exports,health}.py
    worker/{main,queues,recovery,tasks}.py
    model/{main,registry,processor,scheduler,limits}.py
    web/
      package.json  tsconfig.json  vite.config.ts  index.html
      src/{main.tsx,router.tsx,api/,state/,i18n/,styles/,a11y/}
      src/features/{library,upload,ask,answer,evidence,history,export,settings}/
      src/components/{DocumentViewer,QueryBar,ClaimList,SourceDrawer,ViewPicker,DataTable}/
      tests/{e2e,visual,accessibility}/
  packages/
    core/src/patram_qa/
      contracts/{documents,evidence,query,answer,views,events,errors}.py
      ingest/{validate,digest,render,coordinates,layout,reading_order}.py
      readers/{base,patram,native,ocr_baseline,crop,reconcile}.py
      evidence/{tables,charts,footnotes,relations,claims,projections,provenance}.py
      search/{chunk,index,lexical,dense,fusion,rerank,expand,coverage}.py
      language/{normalize,protect,morphology,transliterate,translate,detect,glossary}.py
      reasoning/{plan,validate,operators,units,verify,gate,compose,localize}.py
      presentation/{datasets,derive,rank_views,validate,export}.py
      storage/{postgres,objects,opensearch,snapshots,cache}.py
      runtime/{settings,metrics,traces,errors,cli}.py
    visuals/
      registry/{001-summary...100-quadrant}.yaml
      src/{registry,scales,format,layout,interactions,provenance,accessibility,export}.ts
      src/renderers/{tables,comparison,time,parts,distribution,multivariate,flow,tree,geo,text,kpi}/
      fixtures/{001...100}/{valid,invalid,expected}.json
      tests/{contracts,math,geometry,keyboard,snapshots}/
  prompts/{page,region,table,chart,ground,verify,plan,translate}/v1.txt
  db/migrations/  db/index-templates/
  training/{prepare,dedupe,split,collate,train,evaluate_adapter,promote}.py
  evaluation/
    datasets/{finqa,docvqa,chartqa,multipage,indic,negative}.py
    {manifest,run,score,bootstrap,ablate,diagnose,report}.py
    protocols/{official,pooled,paired,visuals}.yaml
  tests/{unit,contract,integration,golden,adversarial,performance,fixtures}/
  tests/challenges/{C01...C18}/
  infra/{docker/,compose/,monitoring/,backup/,migrations/}
  scripts/{setup,doctor,download_models,seed_public_demo,rebuild_index,verify_release}.py
  artifacts/public/{metrics,figures,model-card,submission}/
  var/{objects,rendered,models,adapters,datasets,indexes,cache,runs,tmp,backups}/
~~~

## Stack and ownership

Use Python 3.11 with uv workspaces, Pydantic 2 strict schemas, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, Redis job queues via Celery, OpenSearch 2 with k-NN, and S3-compatible object APIs backed locally by MinIO. Use PyMuPDF for the native reader and rasterization subject to distribution review. Use a separate Tesseract OCR control on scans. Keep processing modules free of HTTP imports. The API calls domain services. Workers invoke the same services. Only storage modules call databases. A transaction outbox publishes jobs and index mutations. Redis is expendable.

Use Node 22, pnpm, React 19, TypeScript strict mode, Vite, TanStack Query, PDF.js, D3, ELK layered graph layout, bpmn-js viewer, MapLibre with local vector assets and accessible HTML. Use Zod generated or cross-checked against Pydantic JSON Schema. Use Playwright, axe, Vitest, pytest, Hypothesis, Ruff and mypy. Pin exact compatible package versions, model revisions, font files and container digests in the first reproducible build. Test licenses before redistribution. Use Noto fonts for every supported script.

Model environments are separate from API dependencies. Prefer the official Patram environment in guide 06. Default planner is Qwen2.5-7B-Instruct, translation uses AI4Bharat IndicTrans2 English–Indic and Indic–English, transliteration uses IndicXlit, dense uses BAAI/bge-m3 and reranking uses BAAI/bge-reranker-v2-m3. Validate access, supported scripts, offline operation, model terms, embedding dimensions and tokenizer limits in doctor. Resolve exact revisions once and record them. Run auxiliary models sequentially on constrained hardware or on CPU when supported. Do not silently remove a channel.

## Configuration

Precedence is explicit CLI run overrides, environment, selected profile, then defaults. Validate at startup and hash the resolved redacted config. Unknown keys fail. Secrets come only from the environment or mounted secret files.

|Setting group|Defaults and invariants|
|---|---|
|Storage|DATABASE_URL, REDIS_URL, SEARCH_URL, S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY, S3_SECRET_KEY. Bind external UI to loopback. No public database ports.|
|Model|HF_TOKEN only in fetch environment. MODEL_ROOT, MODEL_REVISION, ADAPTER_REVISION, MODEL_ENDPOINT. Require an explicit base or adapter profile. No network fetch on request.|
|Ingest|PDF only, 250 MiB/file, 5,000 pages/file, 40 million rendered pixels per tile, two CPU workers, one GPU request at a time initially. Split oversized tiles with overlap. Reject over-limit inputs before processing.|
|Inference|32,768 total tokens including images. Reserve 4,096 output tokens. Page 120 DPI, crop 300 DPI, retry 400 DPI. Timeout 180 seconds/call, one bounded retry.|
|Search|60 hits per channel per variant, RRF constant 60, rerank 40, expand 12, verify at most six candidate groups before bounded rescue. Exhaustive set operations use typed store scans.|
|Runtime|UTC storage, ISO dates, UTF-8, Decimal precision 38, seed 42, explicit fiscal calendar, 24-hour temporary file expiry, 30-day redacted trace retention. Disable raw prompt logging.|

Implement a cross-platform CLI installable as `patram-qa`. Make targets wrap these commands without adding hidden behavior. Each emits machine-readable output and exits nonzero on failure. Document the environment for each command.

~~~text
uv sync --frozen
pnpm install --frozen-lockfile
docker compose up -d postgres redis opensearch minio
uv run patram-qa doctor --profile local
uv run patram-qa migrate
uv run patram-qa models fetch --manifest configs/models
docker compose up -d model api worker web
uv run patram-qa ingest --collection annual --input var/datasets/demo --wait
uv run patram-qa ask --collection annual --question "Compare revenue by state in 2025"
uv run patram-qa train prepare --config configs/training.yaml
uv run patram-qa train run --config configs/training.yaml
uv run patram-qa evaluate --protocol evaluation/protocols/paired.yaml --split test
uv run patram-qa reindex --collection annual --verify --swap
uv run patram-qa release verify
~~~

Install model/training dependencies through their own locked extra or isolated image. Make the doctor check disk, CUDA, model access, OCR executables, installed language data, queue connectivity, index schema, ports, migrations and font coverage. Emit actionable failure messages. Exclude var/, secrets, raw downloaded datasets, generated caches and private exports from Git. Public artifacts require a manifest of origin and redistribution permission.
