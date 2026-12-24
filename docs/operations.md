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
