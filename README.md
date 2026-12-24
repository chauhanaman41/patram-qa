# Patram 1.5 • Multi-document question answering

The local application runs Patram 1.5 in NF4 on a 6 GiB CUDA laptop with native PDF geometry and crop verification. For this checkout, run the following command from PowerShell and open [the app](http://127.0.0.1:8000/).

```powershell
.\scripts\start.ps1
```

[Two-page report](artifacts/public/submission/report.pdf) · [Captioned walkthrough](artifacts/public/submission/patram-walkthrough.mp4) · [Measurements](artifacts/public/submission/measurements.json) · [Reproduction](docs/operations.md) · [Build log](docs/build-log.md) · [Limitations](docs/limitations.md)

[Latest evaluation](apps/web/src/data/staticEval.json) · [Protocol](docs/decisions/0007-held-out-and-scans.md)

On 1,147 held-out FinQA questions, complete evidence in the top five rose from 329 to 458 with headers (+11.25 percentage points, 95% paired interval 8.79 to 13.67). This measures retrieval only. On 200 direct ChartQA images and questions, the NF4 reader scored 130/200 with a relaxed numeric matcher. The generated scan fixtures and selected spellings are engineering checks. See the limitations before using any figure.

The 883-question FinQA development experiment measured complete evidence retrieval at five. Adding headers moved the count from 270 to 347. The separate PDF and adapter checks used generated examples. No blind QA or training improvement is claimed. The numbered guides below describe the target specification. The build log records actual coverage.

Start with [AGENTS.md](AGENTS.md). Use the following files as one specification.

|Document|Decision it owns|
|---|---|
|[01 · Product and decisions](docs/01-product.md)|Scope, evidence standard, modes, architecture choices, release criteria|
|[02 · Repository](docs/02-repository.md)|Exact target tree, dependencies, settings, commands and deployment boundaries|
|[03 · Contracts](docs/03-contracts.md)|Persistent records, API, errors, trace IDs and worked request|
|[04 · Document processing](docs/04-documents.md)|Page geometry, Patram tasks, crops, tables, charts, reading order and projections|
|[05 · Question answering](docs/05-answering.md)|Language handling, hybrid search, parent expansion, verification and abstention|
|[06 · Patram training](docs/06-training.md)|Model interface, training corpus, LoRA recipe, validation and promotion|
|[07 · Experience](docs/07-experience.md)|Screens, states, source inspection, accessibility and exports|
|[08 · Visualization engine](docs/08-visualization.md)|Selection, typed input, derivations, rendering and acceptance|
|[100 view specifications](docs/views/README.md)|Per-view triggers, required data, visual encoding, rejection and tests|
|[09 · Evaluation](docs/09-evaluation.md)|Public datasets, fair comparisons, negative slices, metrics and release gates|
|[10 · Delivery](docs/10-delivery.md)|Milestones, dependencies, fixtures, CI, operations, video and write-up|
|[11 · Model tasks and examples](docs/11-examples.md)|Prompt templates, JSON targets, worked scenarios and adversarial cases|
|[12 · Challenge coverage](docs/12-challenge-coverage.md)|All 18 risks, implementation milestones, mandatory regression cases and measurement criteria|

### What the finished product must demonstrate

A reviewer asks a question across many English PDFs, including in an Indian language. The system finds the exact passage, cell, or chart evidence, computes supported comparisons, and shows every claim against a highlighted source. It chooses a useful visual automatically and can render any of the 100 requested styles when the evidence supports it. An absent answer is exactly `not found`. The completed submission compares readers and design choices, includes the trained Patram experiment, and states one defensible numerical finding.

Keep the repository local until Patram is verified and the owner approves publication.
