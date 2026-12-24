[CmdletBinding()]
param([switch]$Native,[switch]$NeuralSearch,[int]$Port=8000)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$env:PYTHONPATH = (Get-Location).Path
$env:PYTHONUTF8 = '1'
$env:HF_HOME = Join-Path $env:PYTHONPATH 'var\cache\hf'
$env:HF_HUB_OFFLINE = '1'
$env:PATRAM_PROFILE = 'local'
$env:PATRAM_READER = if ($Native) { 'native' } else { 'local' }
$env:PATRAM_PRECISION = 'nf4'
$env:MODEL_ROOT = 'var/models/patram-small-shards'
$env:DATABASE_URL = if ($Native) { 'sqlite:///var/native-control.db' } else { 'sqlite:///var/live-nf4.db' }
$env:ADAPTER_PATH = ''
$env:ADAPTER_REVISION = ''
$env:PATRAM_NEURAL_SEARCH = if ($NeuralSearch) { '1' } else { '0' }
$env:PATRAM_SEARCH_BF16 = $env:PATRAM_NEURAL_SEARCH
$env:OMP_NUM_THREADS = '4'
if (-not (Test-Path .venv\Scripts\python.exe)) { throw 'Install the project dependencies first. See README.md.' }
if (-not (Test-Path apps\web\dist\index.html)) {
    npm run build
    if ($LASTEXITCODE) { throw 'Web build failed.' }
}
if (-not $Native -and -not (Test-Path "$env:MODEL_ROOT/model.safetensors.index.json")) { throw 'Run python -m scripts.reshard first.' }
if ($NeuralSearch) {
    foreach ($model in 'embedder','reranker') {
        if (-not (Test-Path "var/models/$model/bf16/revision.txt")) { throw 'Run scripts.fetch_search and scripts.pack_search first.' }
    }
}
& .venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port $Port --workers 1
exit $LASTEXITCODE
