# Coding agent entry point

Read README.md, docs/RUNBOOK.md, docs/IMPLEMENTATION.md, docs/EVALUATION.md and docs/VIEWS.md in that order. Reproduce the baseline first. Preserve results/ as the initial run and write experimental outputs under private/runs/<run-id>. Keep the repository local until Patram is verified and publication is authorized. Never commit credentials, gated model files, raw third-party data or private pages.

Edit template.html and views.js, then run build.py. demo.html is a generated snapshot. Keep build.py without arguments deterministic and offline. Do not replace real failures with a fallback labeled Patram. Every milestone requires tests, a run manifest and an explicit remaining-risk note. Distinguish a verified baseline, a wired but unexecuted model path and a future design in all documentation.
