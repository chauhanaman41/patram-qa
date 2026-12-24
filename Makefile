.PHONY: doctor migrate test lint typecheck contracts web-build release-verify

doctor:
	uv run patram-qa doctor --profile local

migrate:
	uv run patram-qa migrate

contracts:
	uv run patram-qa contracts generate

test:
	uv run pytest --junitxml=var/runs/regression.xml

lint:
	uv run ruff check packages apps training evaluation scripts tests

typecheck:
	uv run mypy packages/core/src apps/api apps/worker apps/model training evaluation

web-build:
	npm run typecheck && npm run test && npm run build

release-verify: test
	uv run patram-qa release verify
