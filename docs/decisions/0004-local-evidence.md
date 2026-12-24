# 0004 · Low-memory inference and measured controls

## Evidence and choice

The local RTX 4050 has 6 GiB of VRAM. The pinned checkpoint contains about 15.5 GB of BF16 weights. On Windows the original large mappings sometimes triggered an access violation during a combined run. Quantizing the vision patch projection also changed the input dtype for LayerNorm. Keep the source unchanged and repack tensors in order with per-shard payload digest checks. Use NF4 for supported linear layers, retain the vision patch projection and output head, and limit crops to two on this profile. Keep the BF16 experiment separate.

The NF4 path asks Patram to transcribe the page and re-read selected numeric crops. Native geometry supplies row and column alignment. The native control never loads model weights. Use different databases to avoid digest reuse across readers. Keep optional adapter and BGE runs distinct from the default. A planner-generated search phrase can add retrieval candidates but cannot replace required slots. English evidence stays authoritative.

## Migration, checks and reversal

Run the [operations procedure](../operations.md) in order. The repacked directory, training adapter and search derivatives are local only. Compare lookup, difference, abstention and citations on isolated ingestion. Inspect the raw chart answer for category omissions. Switch back by selecting the original model root, disabling search derivatives and adapters, and reopening a database ingested with that exact reader. Re-ingest for any new profile. Never reuse a result as a blind baseline.

## Storage correction

The original production factory passed a PostgreSQL URL to SQLite. API and CLI now share a factory. PostgreSQL creates an isolated patram_v1 schema with the same serialized JSON and text IDs as local storage and uses parameterized queries and explicit transactions. The earlier UUID/JSONB DDL remains a design reference. Existing public-schema records are not migrated automatically. A fresh bucket and schema are required for a new deployment. Restore the previous profile and its matching object store for rollback. The production integration check creates a disposable loopback database and mocks S3. It provides no evidence of live MinIO, distributed worker behavior or high concurrency.
