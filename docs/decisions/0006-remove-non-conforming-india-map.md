# Decision 0006: Remove Non-Conforming Natural Earth India Map & Disable Placeholder Geo Views

- **Date:** 2026-12-24
- **Status:** Accepted
- **Triggering evidence:**
  1. `packages/visuals/src/assets/india_admin1_ne10m.json` (Natural Earth 1:10m Admin-1) stops Jammu & Kashmir / Ladakh at 35.50°N and does not conform to India's official boundary depiction.
  2. `renderCartogram` (85) and `renderIsopleth` (86) were placeholder geometric shapes rather than true cartogram/contour implementations.
- **Affected interfaces:** `packages/visuals/src/renderers/geo.ts`, `packages/visuals/registry/079..086-*.yaml`, `packages/visuals/fixtures/079..086/expected.json`, `packages/core/src/patram_qa/presentation/validate.py`, `packages/visuals/tests/contracts/visuals.test.ts`, `tests/contract/test_registry_integrity.py`.
- **Decision:**
  1. Remove `india_admin1_ne10m.json` and all imports/coordinate tables from `geo.ts`.
  2. Mark views `79–84` ineligible with `unavailable_reason` requiring an official authoritative boundary asset.
  3. Mark views `85–86` ineligible with `unavailable_reason` pending real cartogram and spatial isopleth implementations.
  4. Keep all 100 registry IDs bound so `release verify` remains intact while never silently rendering non-conforming maps or placeholders.
  5. Note: `india_admin1_ne10m.json` remains in earlier git history commits (`71d9047`, `8c7edc5`); history has not been rewritten pending explicit owner approval.
- **Rollback:** Supply a verified authoritative boundary GeoJSON and real cartogram/isopleth algorithms, then remove `unavailable_reason` from `079..086-*.yaml`.
