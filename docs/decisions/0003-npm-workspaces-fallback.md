# Decision 0003: Package Manager Compatibility (npm + pnpm Workspaces)

- **Date:** 2026-12-24
- **Status:** Accepted
- **Triggering evidence:** Host has Node.js `v24.11.0` and `npm 11.6.1`; `pnpm` is not installed on PATH.
- **Affected interfaces:** Root `package.json`, `pnpm-workspace.yaml`, frontend build/test commands.
- **Decision:** Retain `pnpm-workspace.yaml` as specified in guide 02 and configure standard `"workspaces"` in root `package.json` so both `pnpm` and `npm` resolve `@patram/visuals` and `@patram/web` cleanly. No dependency divergence.
- **Tests:** `npm run typecheck && npm run test && npm run build`.
- **Migration & rollback:** Install `pnpm` on CI/Linux and run `pnpm install --frozen-lockfile`; remove `package-lock.json` only if standardizing exclusively on `pnpm`.
