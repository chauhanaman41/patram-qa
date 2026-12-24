# 10 · Build sequence, operations and submission

Use this as the implementation backlog. M0 is first. Work can continue on independent contracts and visual fixtures while access is pending. A fixture-only pass cannot close a model milestone.

|ID and dependency|Build in this order|Exit evidence|
|---|---|---|
|M0 · foundation|Create guide 02 tree, lock runtime and model tools, CLI, Compose services, lint, CI, environment template, build log and decisions directory.|Clean clone starts, doctor reports real dependencies and explicit missing resources, secrets scan clean.|
|M1 · M0|Implement guide 03 migrations, schemas, strict DTOs, SDK generation, outbox, jobs, versioning, object storage and access filtering.|Migration round trip, idempotent replay, duplicate uploads, stale snapshot and retirement tests.|
|M2 · M1|Implement upload validation, native and OCR readers, coordinate transforms, overlay viewer and fixtures.|Rotated highlights within tolerance, page/folio distinction, failed pages reported, separate native baseline.|
|M3 · M0 and M2|Fetch reviewed Patram snapshot, verify official examples, model server, page and crop prompts, processor budget and retry control.|Real frozen inference traces for text, table, chart and absent question. Confirm image input and no hidden truncation.|
|M4 · M1–M3|Build layout, region graph, table occupancy, chart calibration, context linking, search projections, chunking and immutable activation.|Reconstruct merged headers and cross-page references. Disagreements remain disputed. All three formats share source IDs.|
|M5 · M1 and M4|Index scoped lexical/vector projections, languages, validated plans, fusion, rerank, coverage and expansion.|A wrong-year near duplicate cannot win. Same fact resolved across all nine language variants. Trace every ranking stage.|
|M6 · M3–M5|Implement typed operators, complete-set scans, Patram verification, citation compiler, calibration, rescue and output localization.|Correct operands, qualifiers, protected slots and missing contract on held-out development fixtures. No global top-k arithmetic.|
|M7 · M1, then M6 for integration|Build guide 07 screens, navigation, state, accessibility, source inspection and export.|Browser tests cover all states, zoom, keyboard, source permissions, downloads and refresh.|
|M8 · M1, then M6–M7|Build registry and all 100 visuals by family. Validate binders, numerical transforms and exports. Install approved local boundary assets.|Per-ID positive, invalid, geometry, source, responsive and accessible tests. Demonstrate automatic and requested choices.|
|M9 · M0–M3 before tuning|Acquire datasets, deduplicate, freeze splits and metrics, implement evaluator, negative design, diagnostics and baselines.|Scorer passes hand-calculated cases. Gold inaccessible to pipeline. Official scorer versions and source rights recorded.|
|M10 · M4 and M9|Audit training examples, verify loss masks, run pilot and full LoRA, save/reload, rebuild indexes.|Trained adapter and model card with provenance, or recorded blocking dependency. No promotion without M11.|
|M11 · M5–M10|Run controlled ablations, calibrate, freeze configs, run blind comparisons, bootstrap, review regressions and make promotion decision.|Reproducible predictions, costs, score tables, failures, conclusion and explicit uncertainty.|
|M12 · M11|Harden runtime, disaster recovery, clean-room install, rights review, public demo data, documentation, video and two-page report.|Independent clean-clone rehearsal, all checks passed or disclosed, user approval before public push.|

## Fixtures and CI

Use the [18 challenge checks](12-challenge-coverage.md) as a required regression suite. Register each case at its listed milestone and rerun the complete suite at M11 and M12. Fail release verification for any absent fixture, missing trace, skipped mandatory check or failed deterministic assertion. Report statistical results separately under guide 09.

Build fixtures from source first with independent gold labels. Include a 100-page document with a relevant last page, multicolumn prose interrupted by a full-width table, two columns with repeated headings, rotated scans, decimal superscripts, nested tables, empty cells, same-name issuers, multiple fiscal calendars, superseded amendments, twin charts with opposite legend colors, broken axes, hidden zeroes, external footnotes, near-identical distractor pages, prompt injection text, illegal attachments and interrupted workers.

- Every change runs schema regeneration diff, static checks, unit/property tests, geometry and arithmetic tests, contract fixtures, registry completeness and secret scans.
- Integration CI provisions fresh databases and a small authorized corpus. Kill a worker mid-page, redeliver an event, retry the failed task and verify a single visible snapshot. Test stale answer IDs, concurrent queries during reindex and unauthorized object access.
- Browser CI covers Chromium, Firefox and WebKit at 360, 768 and 1440 px, all scripts, reduced motion and 200% zoom. Keep deterministic fonts, time zone, locale and seeds. Inspect changed baselines manually before accepting.
- Authorized GPU CI runs a real Patram page, crop, table, chart, abstention, token overflow test and adapter reload. Scheduled experiments require a specified compute budget. Never transfer credentials to untrusted pull requests.
- Release CI verifies the entire documented command sequence in a clean checkout, no hidden filesystem dependencies, trained model provenance, 100 renderer reports, aggregate score recomputation, working links and artifact duration/page count.

## Operating instructions

Collect request and stage timings, page counts, queue age, retrieval hits, parser repair frequency, model memory, rejected claims, citation resolution, adapter version and export status. Use opaque IDs, redact text and restrict traces. Start load testing with 100 PDFs totaling 1,000 pages and five concurrent query users on documented hardware. Measure cold/warm throughput, memory growth and p95 response. Set deployment budgets from measurements. Apply bounded GPU queues, cancellation, retries and rate limits. Do not reduce evidence checks under pressure.

Back up PostgreSQL, manifests and original objects together. Prove restore by rebuilding the index against the saved manifest and comparing source/claim counts and sampled answer IDs. Version migrations must have a downgrade or backup restore path. Rebuild indexes into a new generation, verify counts and sample queries, swap alias, then retain prior generation through rollback window. Roll back model, prompts, schema-compatible index and calibrator as a unit. For deletion immediately tombstone the version, deny reads, invalidate derived answers, remove index entries and caches, then purge unreferenced objects and record backup expiration.

|Failure|Safe action|Recovery proof|
|---|---|---|
|Weights inaccessible|Stop real model jobs. Preserve queued work. Continue non-model fixtures separately.|Official sample passes and exact revision is recorded.|
|GPU exhaustion|Retry once with smaller batch or repeatable contextual tiles. Preserve quality flags.|Same evidence and no input truncation on stress page.|
|Index stale|Keep prior valid snapshot. Reject an explicitly unavailable snapshot.|Digest and count reconciliation plus query replay.|
|Disagreement or bad geometry|Quarantine affected claims, inspect crops and transform chain.|Independent recheck and valid highlight.|
|Unsupported language or view|Offer a clarification or eligible alternative while retaining verified results.|No altered numerical slots or invented roles.|
|Poor tuned model|Return to signed-off frozen deployment and record negative result.|Reproduced control scores and cache namespace verified.|

## Final challenge package

Keep the development repository local until Patram is verified and the owner authorizes publication. Before public release inspect Git history as well as the working tree. Prefer a clean publication repository containing only the approved release tree when old artifacts or private history remain. Include license and notices, contributor setup, architecture, CLI and API examples, public source manifest, training scripts and adapter availability, exact evaluator commands, aggregate metrics, limitations, model card and a named release commit.

The finished public demo must ingest real rights-cleared PDFs and answer unseen questions. Bundle an offline replay only as an explicitly labeled alternative. Never present cached responses as live. Demonstrate original and translated queries, selectable regions, complete provenance, one derived calculation, explicit visualization switching and a near-miss rejection.

|Video time|What to capture from the running system|
|---|---|
|0–15 s|Problem, near-duplicate reports and consequences of a wrong year.|
|15–40 s|Source collection, processing status, Patram version and linked overview/crop.|
|40–75 s|Indic or mixed question, original English anchor and exact unit.|
|75–110 s|Cross-document comparison, chart evidence, automatic view and changed view.|
|110–135 s|Wrong state or year, literal missing response and no citation.|
|135–165 s|Headline paired result, denominator, uncertainty, reader baseline, tuning result and failure example.|
|165–175 s|Reproduction command, repository link and limitations. Leave five seconds of margin.|

Deliver a captioned MP4 ≤180 seconds. Page one of the PDF states the problem, impact, method, data, controls and primary measured finding. Page two shows the comparison table, training outcome, language and absent slices, cost, failure analysis, limitations and repository link. Maximum two pages including references. Validate all numeric claims against the frozen run export. If no gain is supported, report the null result and the most informative controlled trade-off.
