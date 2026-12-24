# Decision 0005: SeaweedFS S3 Container and Natural Earth 1:10m Public-Domain Boundaries

- **Date:** 2026-12-24
- **Status:** Accepted
- **Triggering evidence:**
  1. Pulling `minio/minio:RELEASE.2024-10-13T13-34-11Z` from Docker Hub failed with `pull access denied for minio/minio, repository does not exist or may require 'docker login'`, and `quay.io/minio/minio:RELEASE.2024-10-13T13-34-11Z` returned `no such manifest`.
  2. Host Windows PostgreSQL 18 occupies TCP `5432`, preventing default binding of Docker PostgreSQL 16 on `127.0.0.1:5432`.
  3. Map views `79–84` used stylized 4-vertex demo boxes.
- **Affected interfaces:** `compose.yaml`, `packages/visuals/src/renderers/geo.ts`, `packages/visuals/src/assets/india_admin1_ne10m.json`.
- **Decision:**
  1. Use `chrislusf/seaweedfs:latest` (Apache 2.0) running its S3 API on container port `8333` (mapped to `127.0.0.1:9000`). Keep standard `boto3` S3 API usage untouched.
  2. Parameterize host port mapping with `${POSTGRES_HOST_PORT:-5433}:5432` and `${REDIS_HOST_PORT:-6380}:6379` while preserving container-internal `postgres:5432` and `redis:6379` (host port `6379` already answered to a non-container endpoint, verified via container `SET` vs host `GET` mismatch before moving Docker Redis to `6380`).
  3. Bundle simplified **Natural Earth 1:10m Admin-1 States/Provinces** GeoJSON (`adm0_a3 == 'IND'`, 36 features, Public Domain / CC0) in `packages/visuals/src/assets/india_admin1_ne10m.json` with source/license metadata. Note: international Natural Earth boundaries are included for offline rendering; jurisdiction-specific publication requires official boundary review.
- **Tests:** Live Docker verification script `scripts/verify_docker_stack.py` exercises PostgreSQL 16, SeaweedFS S3, OpenSearch 2.17.1 (including `knn_vector`), and Redis 7 end-to-end and saves proof to `var/runs/docker-stack.json`.
- **Rollback:** Point `S3_ENDPOINT` to any S3-compatible endpoint (MinIO/AWS/R2) without changing application code; swap the GeoJSON asset to any reviewed official file sharing `properties.code` (`IN-XX` stripped).
