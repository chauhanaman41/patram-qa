# 0007 · Held-out evaluation and scan recovery

## Evaluation boundaries

Use 363cb0a as the frozen FinQA retrieval baseline. Checked that the source tree at 77a45f9 had no changes to evaluation/run.py, bootstrap.py or the lexical ranker against that baseline. The owner authorized one local test confirmation with no redistribution. The test runner adds an input digest, a dedicated output directory, a split label and an exclusive start marker. It leaves chunk generation, modes, queries, ranking, scoring and statistical settings unchanged. Keep the marker and all test records local. Do not repeat this run. Only aggregate metrics appear in the UI.

The pinned test.json at czyssrs/FinQA revision 0f16e2867befa6840783e58be38c9efb9229d742 has SHA-256 831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc. Report complete evidence at five, paired by issuer with 10,000 resamples and seed 42. The report uses supplied records in an isolated index. This protocol excludes OCR, generated answers and serving collections.

For ChartQA sample 100 human and 100 machine questions without replacement with Python Random(42), then shuffle the joint list with the same generator. Freeze source, indices, runtime, revision, prompt, decoding and scoring in var/runs/chartqa/nf4/manifest.json before reading answers. Each complete observation is appended once. Never replace predictions on restart. Evaluate raw short answers with the existing relaxed matcher and any listed reference. Numeric comparisons strip commas and percent signs, with a 5% relative allowance or absolute error below 1e-9 for zero. Other answers require case-insensitive equality. This is a local diagnostic. Do not extrapolate to official full-split performance. Keep images, labels and predictions out of application indexes and published assets.

## Image-only PDFs

The original OCR control dropped both demo table bodies. If a nonblank PDF page has no native text, render at 300 DPI and detect a single connected ruled grid. Recover text from inset cells plus the surrounding title and note. Reject incomplete lines, empty cells and ambiguous separators. Store actual cell positions and preserve Patram page reads and verification when enabled. Without the English OCR binding or a valid grid, retain the previous reader path. Never treat missing OCR as proof that a document lacks a value.

Re-ingest in a new collection to apply the new projection. Retain the previous snapshot for reversal. The check covers only axis-aligned, single-line, ruled tables. It gives no general estimate for skewed, merged, multi-table or borderless scans.

## Availability and reversibility

A missing HTTP model, wrong model revision, adapter or precision now fails readiness. S3 health requires a successful response. The live verification uses temporary search resources and the native control. Use a prior matching API and web build together for rollback. Preserve databases and volume contents. Keep the eight geographic views disabled per 0006.
