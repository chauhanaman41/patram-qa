# Reproduction and operations

Work from the repository root in PowerShell. Use the existing virtual environment on this workstation. Do not run dependency synchronization during inference. The local model is loaded lazily. Use one GPU worker at a time.

## Run the reader

```powershell
.\scripts\start.ps1
# In another terminal
Invoke-RestMethod http://127.0.0.1:8000/v1/health/ready
```

Open http://127.0.0.1:8000/ and create a collection. Upload an English PDF. For the example, use `var/datasets/demo/Annual_Report_Demo.pdf`. Ask "Punjab ka revenue FY2024 se FY2025 tak kitna badha?" and inspect both highlighted sources. The first ingestion includes model loading. Stop the server with Ctrl+C before training or testing another reader. Use `-Native` for a separate control database. The ready probe checks local file presence and configuration. Only inference verifies the model.

## Prepare a fresh machine

Use Python 3.11, Node 22 or 24, npm and uv. Authenticate with an account already granted access. Keep weights and credentials outside Git. The CUDA wheel selection below matches the tested Windows environment.

```powershell
uv sync --locked --extra dev --extra model --extra nf4 --extra media
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
$env:PYTHONPATH = "$PWD"
uv pip install --python .venv\Scripts\python.exe --index-url https://download.pytorch.org/whl/cu128 --reinstall-package torch --reinstall-package torchvision torch==2.10.0 torchvision==0.25.0
npm ci
npm run build
python -m scripts.download_models
python -m scripts.reshard
python -m scripts.seed_public_demo
python -m scripts.fetch_search
python -m scripts.pack_search
```

The search downloads and derivative packs are optional for the default profile. The download script validates the pinned revision and file digests. Allow space for both copies. The CUDA-specific wheels are a platform override. Repeating uv sync can change that selection.

## Reproduce evidence

> **Note:** `pytest` and `patram-qa release verify` check deterministic contracts, challenges (`C01–C18`), and the 100-view registry only. Reproducing individual benchmark and smoke results requires the separate commands below (plus pinned external weights/datasets). See [reviewer FAQ](review-faq.md) for constraint explanations (6 GiB RTX 4050, gated IndicTrans2 HTTP `403`, locked one-time FinQA test split).

Use a new terminal with the virtual environment on PATH and the repository root as PYTHONPATH. Do not set an adapter for the baseline. The report reads local run files. Archive prior measurements before rerunning the same profile.

```powershell
$env:MODEL_ROOT = "var/models/patram-small-shards"
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = "4"
python -m scripts.model_smoke --precision nf4
python -m scripts.check_reader --reader native
python -m scripts.check_reader --reader local
python -m scripts.training_smoke
$env:ADAPTER_PATH = "var/runs/training-smoke/adapter"
$env:ADAPTER_REVISION = "synthetic-smoke"
python -m scripts.check_reader --reader local
Remove-Item Env:ADAPTER_PATH,Env:ADAPTER_REVISION
$env:PATRAM_READER = "local"
$env:PATRAM_PRECISION = "nf4"
python -m scripts.record
Invoke-WebRequest https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json -OutFile var/datasets/finqa-dev.json
patram-qa evaluate
Invoke-WebRequest https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata -OutFile var/models/eng.traineddata
python -m evaluation.ocr
python -m scripts.submission
```

The recorder needs Chrome. The FinQA runner rejects any split whose SHA-256 differs from the recorded input. The OCR control uses a system binary or tesserocr with local trained data. Official checkpoint examples must remain in the original model root. The four training rows exist only for exercising optimizer steps. For a reviewed manifest use `patram-qa train run --manifest reviewed.jsonl --output var/runs/candidate --precision bf16` on a suitable host. Review guide 06 before promotion.

## Production checks

Use a separate environment with extras prod and storage-test. Set PG_BIN to a directory containing initdb and pg_ctl. Run `python -m scripts.check_production` as an unprivileged user. This creates a temporary PostgreSQL server on loopback and uses Moto for S3. The PostgreSQL role needs schema creation rights. The production service expects an existing bucket.

`docker compose --profile full config -q` validates the manifest. On a Docker host with GPU access, configure unique database and object store credentials and run `docker compose --profile full up -d --build`. Test every service before routing traffic. OpenSearch and Celery containers alone do not turn local query execution into a distributed index or worker pipeline. Keep ports private.

For diagnostics inspect var/runs, the reader label, revision, precision and snapshot. Never expose raw prompts, model files, source PDFs or credentials through public artifacts. Stop on a missing model or a disagreed value. Restore matching database, objects, model and config together.

## Optional retrieval and language settings

Use `.\scripts\start.ps1 -NeuralSearch` for BGE on CPU with the local BF16 search shards. The joint check used PATRAM_NEURAL_SEARCH=1, PATRAM_SEARCH_BF16=1 and the local Patram NF4 profile. For the native reader BGE control, use PATRAM_SEARCH_BF16=0 and run scripts.check_reader with --reader native. Run each configuration in a separate process.

PATRAM_QWEN=1 requests an additional search phrase using the local planner. PATRAM_INDICTRANS=1 requests an IndicTrans2 pivot and localization for supported scripts. Both are opt-in and unverified on this machine. Use only approved, revision-checked model directories and reviewed local code. The default launcher does not download or accept model terms.

## December validation runs

Keep checkout, caches and scratch directories on a volume with free space. Run one model job at a time. Use the [evaluation decision](decisions/0007-held-out-and-scans.md) for split and metric details.

- The approved held-out FinQA run is complete. Read var/runs/finqa-test/scores.json locally. The CLI evaluate command continues to target development data. Never remove the exclusive test marker to rerun a comparison.
- ChartQA uses the chart dependency extra and local HF snapshot. Place the pinned parquet at var/datasets/chartqa-test.parquet, then use python -m evaluation.chart_sample. A restart requires a matching manifest and exact prediction prefix. Scores are saved after every selected row has an output. The BF16 option requires a separate suitable host. Compare only like-for-like indices and preprocessing.
- With tesserocr and var/models/eng.traineddata installed, run python -m evaluation.scan_check in a clean native environment. For the separate model check set PATRAM_READER=local, PATRAM_PRECISION=nf4 and MODEL_ROOT=var/models/patram-small-shards. Outputs use separate scans-native and scans-local files.
- Isolated IndicXlit testing uses Python 3.10, Torch 2.10.0 CPU and NumPy 1.26.4. Run scripts/check_xlit.py using that interpreter. This greedy decoder checks spellings independently of the QA service. It does not supply a sentence translator.
- API and web host port overrides are API_HOST_PORT and WEB_HOST_PORT. COMPOSE_READER defaults to http. Set COMPOSE_MODEL_ENDPOINT for an external model service. The readiness probe requires matching checkpoint revision, adapter revision and precision. To verify backing services start postgres, redis, opensearch and s3 with docker compose up -d --wait and run python -m scripts.verify_docker_stack. The check creates a native-reader verification collection and content-addressed PDF. Redis keys and temporary search indexes are short-lived.

## Running the verified Docker control

From a PowerShell session at the repository root, build the web bundle before mounting it read-only. The CPU control uses the seven named services. The model container remains off. The production profile uses the HTTP model by default when the local override is omitted. Use distinct credentials and private ports.

```powershell
npm run build
$env:API_HOST_PORT = "18000"
$env:WEB_HOST_PORT = "15173"
docker compose -f compose.yaml -f compose.local-web.yaml --profile full up -d --build postgres redis opensearch s3 api worker web
python -m scripts.verify_docker_stack
python -m scripts.check_compose_qa
```

The backing-service check creates the bucket if absent. The proxy test creates a separate verification collection and submits a read-only projection check to Celery. A successful worker response does not imply asynchronous ingestion. Open http://127.0.0.1:15173 for the native control. The static evaluation snapshot is used when no local runs exist in the container. A previously started source server must be restarted to load updated Python modules. Avoid running model tests concurrently with image builds on a low-memory workstation.
