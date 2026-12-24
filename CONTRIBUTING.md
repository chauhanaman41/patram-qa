# Contributing

Read `AGENTS.md`, `README.md`, and guides `docs/01-product.md` through `docs/12-challenge-coverage.md` before changing contracts, retrieval, rendering, or evaluation logic.

## Standards

- Keep processing modules (`packages/core/src/patram_qa/`) free of HTTP framework imports.
- Regenerate schemas (`uv run patram-qa contracts generate`) whenever Pydantic contracts change.
- Every visualization ID `1–100` must remain bound to a real renderer with valid, missing-field, and invalid-grain fixtures.
- Never include test questions, expected answers, or gold boxes in serving indexes or training manifests.
- Record deviations from specification defaults in `docs/decisions/` with evidence, comparison, tests, migration, and rollback.
- Run `pytest`, `ruff check`, `mypy`, and frontend `npm test` / `tsc --noEmit` before submitting changes.
