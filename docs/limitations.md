# Release boundaries

The local build is usable. Publication and promotion remain blocked. The [build log](build-log.md) distinguishes regression checks, synthetic model checks and the public development experiment.

|Area|What the evidence supports|What is still required|
|---|---|---|
|Patram 1.5|Pinned 7B revision 02bef1fe7f87ee19288aacca852a7314567e3d96 runs in NF4. Native PDF geometry and typed values contribute to answers. A chart example omitted category detail.|Run the frozen BF16 comparison and review difficult charts, tiny labels, scans, reading order and footnote alignment on independent data.|
|Language and retrieval|Local glossary planning and original-language search work on the supplied examples. BGE-M3 and the BGE reranker passed the example workflow. IndicXlit files are present.|Both IndicTrans2 repositories denied access. The owner must obtain approval before loading these models. IndicTransToolkit, checkpoint code review and translation audits remain necessary. IndicXlit inference and Qwen 7B were not verified. Keep the optional flags off.|
|Training|A generated four-example run exercised Q/V LoRA, two optimizer steps, save and reload. Its results are isolated from serving.|No independently approved pilot or 6,000-example training set was supplied. No tuned model is promoted. The BF16 training recipe needs a suitable GPU host and reviewed data.|
|Evaluation|FinQA development retrieval, a two-page OCR control and synthetic challenge tests ran.|Official QA results on FinQA, DocVQA, MP-DocVQA and ChartQA, 300+ positive and 300+ negative calibration audits, independent 3,240-query blind testing and human adjudication remain unmeasured.|
|Operations|Local SQLite and the production PostgreSQL path with mocked S3 were exercised. Compose configuration parses.|The Docker daemon was unavailable. Live MinIO, PostgreSQL 16, distributed worker and OpenSearch integration, failover and load tests are unverified. The serving index is built in process and jobs currently run synchronously. Do not expose the local service to untrusted networks.|
|Graphics and publication|100 renderer registrations and their fixtures are present. The browser walkthrough covers selected views.|Full independent visual inspection, accessibility and export audits, rights review for map boundaries and dependencies, and owner approval are required before public distribution. Demo boundaries are illustrative.|

Do not interpret a successful structural check, synthetic test or a development-set improvement as a blind pass. The video shows timed captures from a real browser session and omits waiting during model loading. Its timing is unsuitable for latency estimates.
