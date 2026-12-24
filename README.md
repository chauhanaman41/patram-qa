# Folio · Evidence desk

A local prototype and implementation handoff for the Patram 1.5 challenge. [Open the self-contained demo](demo.html) in a browser. [Watch the 51-second walkthrough](walkthrough.mp4) or [read the two-page report](report.pdf).

**Finding.** On 883 FinQA development questions searched across 299 pages, the top five results contained every annotated evidence record for 31.8% of questions with bare rows, 41.7% with column names, and 44.7% after adding same-page support. This measures evidence retrieval on supplied records. No model generated these numbers.

**Status.** The offline demo uses PyMuPDF and English synthetic reports. A constrained query parser supports two metrics, three states, 2023–25, selected Indic phrases and comparisons. Every value links to a region on the original page. Try “Punjab revenue trend”, “केरल का राजस्व २०२५”, “Kerala orders 2025”, then “Kerala orders 2026”. Unknown terms, conflicting figures and unsupported filters can yield false abstentions. The answer contract for missing evidence is exactly `not found`. Numerical outputs use source units.

The demo renders 43 views and names all 100. See [the renderer inventory](docs/VIEWS.md) for the 57 table fallbacks. The native CLI searches other text PDFs. The Patram reader, verifier and LoRA training code are experimental and unexecuted. No gated weights, trained adapter, dense model, general translator or production service are bundled. Keep this repository local pending model verification.

## Start here

1. Open demo.html directly. No server or installation needed.
2. Read [RUNBOOK](docs/RUNBOOK.md) for reproducible commands and model setup.
3. Follow [the coding-agent plan](docs/IMPLEMENTATION.md) in order. Use [the evaluation protocol](docs/EVALUATION.md) for acceptance.
4. Inspect [pooled results](results/corpus.json), [page-local results](results/summary.json), [synthetic queries](results/smoke.json) and [crop coverage](results/coverage.json).

Sources include [BharatGen's model card](https://huggingface.co/bharatgenai/Patram1.5-7B), [FinQA](https://github.com/czyssrs/FinQA), and [the FinQA paper](https://aclanthology.org/2021.emnlp-main.300/). Respect upstream access and redistribution terms. The original FinQA download stays in private/. Do not publish uploaded documents, access credentials, model files or private reports.
