# 12 · Challenge coverage and acceptance tests

This is the implementation checklist for all 18 requested risks. Each row defines a mandatory test for the future system. Coverage here means the design and test are specified. No runtime results are claimed.

Use [document processing](04-documents.md), [question answering](05-answering.md), [API contracts](03-contracts.md), [evaluation](09-evaluation.md) and [worked fixtures](11-examples.md) together. M numbers refer to [delivery milestones](10-delivery.md). Experiment letters refer to guide 09.

## 1 · Document parsing and layout

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C01 · M4|Format loss. Keep canonical JSON, semantic HTML, flattened Markdown and compact search text linked by leaf IDs.|Use merged year headings, repeated labels and a nested grid. All projected values must resolve to the same original cells, header paths, units, notes and page. No invented duplicate amounts.|B · round-trip identity, retrieval recall and embedding tokens|
|C02 · M3–M4|Whole-page blur. Apply Patram overview, geometry proposals, 300 DPI detail and bounded 400 DPI retry.|Put 1.08 beside 1.80 and a superscript in a dense scan. Force a missed overview region. The independent proposal must schedule a crop. Verify exact digits and note on a readable case. Disputed evidence cannot be asserted.|D · numeric exact match and detail calls per page|
|C03 · M4|Crop loses meaning. Link title, units, axes, legend and external footnotes to each detail region.|Crop out the legend and “excludes returns”. Recover both from the overview or linked crops. Swap the legend and require the corresponding change in series identity. Removing the only unit anchor blocks an exact amount.|D/F · complete context coverage and wrong-unit rate|
|C04 · M4|Reading-order errors. Segment spanning bands, sort columns, preserve continuations and suppress only repeated furniture.|Build two columns interrupted by a full-width table, a repeated header and a unique legal footer. Assert the exact block order, no repeated header in body text, no cross-column splice and a retained exception.|A/C · pairwise inversions and qualifier recall|

## 2 · Chunking and indexing

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C05 · M4|Mid-thought and mid-table cuts. Use structural boundaries, complete row keys and mandatory dependency links.|Place a decimal at a window boundary, an oversized cell and an exception in the next paragraph. Reassemble each with its heading and caveat. A locator fragment alone cannot support the claim.|C · broken rows, orphaned qualifiers and complete evidence recall|
|C06 · M5|Child precision versus parent context. Retrieve compact children, then expand only necessary dependencies within the processor budget.|Insert the same amount under two sections with opposite exclusions in a 100-page report. Retrieve the right child and its exception. Force overflow and verify complete groups survive partitioning, with no input over 28,672 tokens.|C · support recall at matched reader tokens and overflow count|
|C07 · M5|Numeric and identifier recall. Combine protected keyword fields, BM25 and dense search with reserved exact candidates.|Query AB-007 in FY2025 with AB-07, AB-007A and FY2024 distractors. Suppress the dense match. The exact row must survive retrieval and ranking. Removing it must never yield a near match.|E · exact-identifier Recall@5 and wrong-period answers|

## 3 · Table and chart retrieval

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C08 · M4–M6|Raw grids match natural questions poorly. Search labeled table descriptions and row facts, then execute on structured data.|Ask for the largest domestic revenue increase in a paraphrase. Include a subtotal and put the winning row beyond top five. The result must use the full eligible population, exclude subtotals and cite both source periods. A summary alone is insufficient.|F · table support recall, correct operands and execution accuracy|
|C09 · M3–M6|Chart blindness. Extract axis scales, legends, marker identity and labeled points. Verify cropped images and bound estimated values.|Use a dual-axis image chart with switched colors and an interval [19.5,20.5]. Answer “above 18?” when supported. Reject “above 20?” and exact-value requests. Require full ordered series support for a monotonic trend.|D/F · series binding, exact values, interval decisions and chart QA|

## 4 · Indian-language questions over English pages

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C10 · M5|Inflection and script mismatch. Use reviewed surface forms, reversible morphology, protected slots and multilingual retrieval.|Run all five inflected Punjab phrases in guide 05 with native digits and competing prefix matches. Require the same canonical entity, period and evidence as English. Unknown stems cannot authorize a match.|G · matched entity, evidence parity and recall by script|
|C11 · M5|Code mixing and transliteration. Keep the original, translate and transliterate selectively, and expand only verified aliases.|Ask the same question in Hinglish, Tanglish and Tenglish with a Latin policy code. Repeat using only its documented long name. Preserve the right code and source. An ambiguous abbreviation must trigger clarification.|G · acronym preservation and code-mixed support accuracy|
|C12 · M5–M6|Translation and entity drift. Validate English facts before localization and check relationship direction, exclusions and literals.|Inject “at least” for “at most”, exchange payer and recipient, and change crore to lakh without conversion. Reject each rewrite even if numbers match. A failed final localization must keep the verified English claim and citations.|G · protected-slot, relationship and qualifier errors|

## 5 · Citations and abstention

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C13 · M6|Near-miss hallucination. Require the complete tuple on linked evidence and verified operands. Similarity cannot bypass a mismatch.|Keep the right number in a different state, year or metric. Mutate one slot at a time. All genuinely absent cases must return the guide 03 missing body. Restore the exact fact and require the supported answer.|H · false answers by mutation and matched positive accuracy|
|C14 · M6|Over-abstention. Calibrate risk, then attempt one evidence-preserving rescue for eligible marginal cases.|Supply a hard-valid Indic chart candidate 0.05 below the frozen threshold and a stronger supported crop on retry. Require one recovery. Repeat with a wrong year and require rejection. Confirm no retry loop or threshold change.|H · recovered positives, new false answers, incremental cost and slice-level risk|
|C15 · M2–M6|Brittle provenance. Store document version, physical index, folio, transforms and all contributing anchors.|Use a rotated cover, duplicate printed folios and a table spanning physical pages 3 and 4. The computed mark must open both pages with correct boxes within two rendered pixels. A same-number row elsewhere fails citation verification.|A/I · pointer integrity, complete page support and overlay error|
|C16 · M6–M7|Inconsistent abstention. Use one server serializer and a locale-independent sentinel.|Assert the exact parsed object below for all nine variants through API and CLI. The UI shows only the sentinel in the answer region, no visual or stale references. Ambiguity, missing permission and processing failure must follow separate paths.|H · exact contract rate and incorrect error classification|

~~~json
{"answer":"not found","citations":[]}
~~~

## 6 · Evaluation and debugging

|ID and milestone|Risk and required solution|Mandatory fixture and pass condition|Measure|
|---|---|---|---|
|C17 · M9–M11|Entangled pipeline failures. Capture each boundary and run isolated and cumulative oracle replays.|Inject a wrong legend, changed translation, detached row, omitted candidate, rerank eviction and false gate rejection separately. Each must identify the injected stage. Combine the first two and retain both causes. No oracle prediction may enter the primary run.|A–I · stage attribution, recovery per intervention and unresolved failures|
|C18 · M9–M11|Under-tested negatives. Freeze matched minimal pairs with verified absence and hard positives across modalities and languages.|Assert 180 unique pairs, 162 modality × mutation × language cells, ten positive and ten negative requests per cell and 3,240 unique request IDs. Reject family leakage, missing reviewers, duplicate prompts masquerading as new facts and negatives answerable from another document.|G/H · per-cell false answers, missed positives, denominators and family-cluster intervals|

## Completion evidence

For each ID create a fixture directory under tests/challenges/, a reviewed expected result, a positive control, a failure injection and a test that checks the stated condition. Keep blind records separate from developer fixtures. Save challenge_id, case_id, code revision, configuration digest, input manifest, expected invariant, observed result, trace ID, artifact paths, status and reviewer in the run ledger. Allowed states are pending, passed, failed and blocked. Missing access is blocked. An implemented branch with no test is pending. Neither counts as passed.

At M11 generate a coverage table by challenge ID with deterministic results, experiment arm, sample counts, metric deltas and any unresolved issues. At M12 validate all 18 IDs and the separate 100-view suite. Passing these fixtures establishes regression coverage. Claims about general performance must come from guide 09's independent evaluation.
