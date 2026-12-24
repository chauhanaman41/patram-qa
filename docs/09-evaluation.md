# 09 · Evaluation design and release gates

All quantities below are planned budgets, target criteria or example calculations. Fill result tables only from versioned predictions. Never characterize a development experiment as a held-out model score.

## Primary question

Does the trained Patram pipeline with overview plus detail, structure-aware retrieval and a verification gate improve the fraction of fully supported correct answers compared with a native PDF reader under the same downstream budget? Also compare the tuned adapter with frozen Patram. Pre-register both contrasts, the main metric, dataset mixture and thresholds in evaluation/protocols/paired.yaml before the blind run. Disclose all secondary explorations.

## Data and splits

|Source|What to evaluate|Control|
|---|---|---|
|[FinQA](https://github.com/czyssrs/FinQA)|Table and prose evidence, arithmetic, execution accuracy and annotated evidence IDs|Use official programs only in scoring. Use provided rows for retrieval-only controls. Require original page images and verified alignment for a visual-reader comparison.|
|[DocVQA](https://www.docvqa.org/)|Page reading, ANLS and acceptance of equivalent reference answers|Use official evaluator and split. Report submission-only labels as unavailable until scored.|
|[MP-DocVQA](https://www.docvqa.org/datasets/mp-docvqa)|Multi-page localization, answer accuracy and joint page-answer success|Restrict scope to supplied document for official scores. Separately report pooled distractors.|
|[ChartQA](https://github.com/vis-nlp/ChartQA)|Visual table/series extraction, compositional chart questions and official relaxed accuracy|Keep human and augmented slices separate. Add strict unit, label and exact-number diagnostics.|
|Custom cross-document set|Page conflicts, qualifiers, cross-file calculations, negative answers, Indian-language parity and view routing|Use rights-cleared source files outside training. Never derive ground truth solely from the candidate model.|

For every dataset record URL, revision, file digest, rights, scorer commit, allowed split and inaccessible labels. If public test labels are withheld use the authorized evaluation route or a named validation split, never guessed answers. Include at least one publicly scored answer benchmark and a distinct multi-page retrieval benchmark. Keep supplied-text metrics separate from image-based end-to-end measurements.

Prepare a blind custom panel of 180 supported facts, 60 each prose, table and chart, across at least 30 independent document families. Include 45 cross-document questions and 30 multi-page questions, allowing overlap. Pair each with a minimal negative. Balance 30 each wrong year, state/entity, metric, unit, qualifier and absent document/version. Verify absence against the whole selected corpus. Include near-duplicate positives that still have valid evidence. Render each pair in English, Hindi, Tamil, Telugu, Bengali, Marathi, Hinglish, Tanglish and Tenglish for 3,240 queries. These are 180 correlated pairs, not 3,240 independent facts. Add separate cases for conflicting evidence, incomplete processing and ambiguous scope. Never assign those cases an absent label.

Use distinct families for development and calibration. Target at least 300 answerable and 300 absent independent calibration items, stratified by modality. If the selected ceiling cannot be certified, expand the calibration set or report the gate as unverified. Do not loosen it after seeing test outcomes. Two independent reviewers label answers, supporting page sets, permitted alternative spans, exactness, units, calculation and reasons for absence. A third adjudicates disagreements. Publish agreement and exclusion counts by slice.

Each evaluation record requires question_id, pair_id, family_id, split, source version hashes, query, language, code_mix, modality, answerability, reference answers, acceptable evidence sets, required qualifiers, operator, value precision, expected view family, negative_type and ambiguity flags. Gold labels live in separate storage reachable only by the scorer. Freeze manifests and confirm no image, page, crop, issuer or generated-template overlap with training.

## Comparison matrix

Hold all unmentioned factors fixed. Use the same query IDs, source permissions, tokenizer, retrieval budget, maximum verified groups, output budget and scorer per contrast. Log actual tokens, pixels, runtime and number of calls. Where equal budgets are impossible, report both quality and cost curves.

|ID|Variable|Required arms|
|---|---|---|
|A|Reader|Native PyMuPDF, Tesseract on same rasterized pages, frozen Patram, tuned Patram. Measure parsing and full QA separately.|
|B|Format|Markdown, semantic HTML, JSON and compact labeled rows. First match content and column paths exactly, then remove headers in a separate loss experiment.|
|C|Chunking|Fixed 256/32 windows, paragraph/row/series children, parent alone, retrieved child with parent expansion. Match total reader tokens and log partial rows.|
|D|Image input|Overview 120 DPI, region-only 300 DPI, region with external context, paired overview plus 300 DPI, paired with targeted retry. Freeze non-gold proposals. Oracle boxes are diagnostic only.|
|E|Search|BM25, dense only, fused, fused with cross-encoder, page-support bonus, page diversity. Same final candidate budget.|
|F|Tables and charts|Raw grid vs labeled leaf records vs dual summary and structure. Chart OCR only vs structured points vs crop verification.|
|G|Languages|Original, translated, original plus translated, with protected entities, with transliteration. Pair against English evidence.|
|H|Abstention|Ungated reader, exact constraints, calibrated gate, calibrated gate plus bounded rescue. Include difficult positives and plausible negatives.|
|I|Training|Frozen weights, LoRA verifier only on fixed index, LoRA ingestion plus verifier with regenerated index. Report three seeds and frozen deployment result.|
|J|Presentation|100 valid explicit requests, 100 invalid, 100 plain-language intents, alternative wording, code-mixed prompts and mark-to-page checks.|

Run one-factor experiments on development. Freeze native, frozen and selected tuned configurations before blind testing. If a resource limit curtails the matrix, publish the missing arms and cost, never fabricate numbers. For pooled FinQA group by unique source PDF page, assert identical repeated content, remove question suffixes, concatenate pre_text and post_text with original indices, retain table row indices, and score gold_inds only after ranking. Report known-page and pooled diagnostics separately. Questions that omit issuer or period may be ambiguous outside the official context.

## Scoring contract

- **Primary supported accuracy** = answerable queries with correct answer, all required qualifiers, every claim supported, all citations resolving, no extraneous unsupported claims, divided by all answerable queries. An abstention, timeout, parser failure or crash on an answerable item counts as failure. When several support sets are valid, accept any complete one.
- **Retrieval** reports complete support@1/5/10, mean fraction of required evidence recovered, any gold-page hit, MRR of first valid item and nDCG with predeclared relevance. Score leaf records, not mere window intersection. For a window require the full necessary span and unit or separately verified dependencies.
- **Citations** report claim-level support precision, required-claim coverage, page-set precision/recall, pointer resolution and box overlap against manual regions. Report separately for computed answers and visual marks. A correct page containing the same numeral in another row fails support.
- **Reader** reports character error, normalized numeric cell exact match with header path, merged-span accuracy, reading-order pair inversions, point/series alignment, exact versus approximate chart values and units. For benchmarks use their pinned official normalization and tolerances. In the custom set compare decimals in normalized units at the declared precision. No tolerance for incorrect period or entity.
- **Abstention** reports false answer rate on absent queries, missed answer rate on supported queries, exact missing-contract accuracy, selective risk, coverage, Brier score and calibration error in ten equal-frequency bins. Count any malformed or failed absent response as a negative-case failure. Report system errors independently. Plot risk versus coverage.
- **Language** reports English-paired answer gap, identical evidence rate, protected-token preservation, translation failures and first-failed-stage breakdown. **Views** report eligibility precision, valid render rate, automatic intent top-1 and top-3, mark lineage coverage and export parity. Include denominators.
- **Cost and impact** report index bytes/page, GPU peak, pages/minute, calls/query, p50/p95 cold and warm latency, token and pixel cost. For reviewer effort use a counterbalanced manual versus assisted task study with matched questions. Record median time to find and verify an answer, completion and errors. If unavailable make no time-saving claim.

Compute paired 95% intervals using 10,000 bootstrap resamples by document family, keeping every translation, negative and version together. Seed 42. Preserve raw per-item predictions and report percentage-point deltas, counts, macro averages by modality/language and micro averages. For a calibration ceiling use a one-sided 95% Wilson upper bound on independent negative items, counting any false answer within a variant family as failure. Report a cluster sensitivity analysis. Mark exploratory contrasts and control multiple testing when claiming significance across them.

## Diagnostics and gates

### Matched negative coverage and rescue

Allocate the 180 blind pairs in a 3 × 6 matrix. Each modality (prose, table, chart) supplies ten pairs per mutation (year, state/entity, metric, unit, qualifier, absent document/version). Render each pair in all nine language variants. This gives 162 modality × mutation × language cells with ten positive and ten negative prompts each. Keep family IDs across translations. Require a nearby plausible distractor in every pair and record the distractor anchor and the one changed constraint. Treat compatible unit conversions, synonyms, fiscal equivalences and facts derivable from other pages as possible positives. Replace a negative if either reviewer finds valid alternate evidence. For absent versions ask about an unavailable version within a valid collection, not an invalid API resource ID.

Before the blind run build a separate calibration-fit pool for fitting the support model, a threshold-selection pool for choosing the operating point, and an untouched calibration-audit pool for checking the fixed threshold. Split by document family. Apply the earlier 300 positive and 300 negative minimum targets to the independent audit pool. Keep the audit separate from the final blind panel. Do not repeatedly adjust a threshold against the audit. An uncertified bound requires a new independent audit after development. Use one family-level trial per independent unit for the Wilson check. Report actual independent counts separately from variant counts.

Compare rescue disabled and enabled on identical inputs using the same threshold. Run the whole policy including the single rescue in calibration and blind scoring. For each language × modality show initial supported correct, initially rejected answerable, recovered correct, previously safe negatives turned into false answers, total false answers, incremental calls and latency. Report both recovery per initially rejected positive and overall change in supported accuracy. Never lower the evidence requirements for any script or modality. A zero denominator is unavailable. Report raw counts for small cells and do not claim a safety ceiling from ten examples.

### Replay procedure

Persist a redacted event per stage under the same trace ID with stage name, ordered attempt, parent event ID, input/output artifact digests, snapshot, model and prompt revisions, candidate IDs and ranks before and after filtering, score components, dependency IDs, token use, gate threshold, decision, reason and latency. Limit private replay artifacts to authorized evaluation storage. Log both initial and rescue paths. Produce a first-failure label by comparing the following checkpoints to independent annotations in the offline scorer.

|Checkpoint|Failure criterion|Controlled replay intervention|
|---|---|---|
|Geometry and parse|Correct source pixels or the required value, label or qualifier missing or misbound|Supply reviewed boxes, then reviewed structured records in a separate run|
|Projection and chunking|Correct source exists but no indexed child can reach its required dependencies|Inject the complete gold child and its dependency links into an isolated evaluation index|
|Translation and plan|Original slots or relationships changed or omitted|Replace the pivot with reviewed English, then the full typed plan separately|
|Candidate retrieval|No complete acceptable evidence set survives the union of search channels|Insert missing gold candidates at the candidate boundary while preserving budget|
|Rerank and expansion|Gold present before ranking but lost in selection or context packing|Force gold order, then complete evidence expansion separately|
|Verification and computation|Correct evidence available but read, bound or computed incorrectly|Supply verified operands and compare typed operation output to the reference|
|Gate|A hard-valid supported candidate is rejected, or an unsupported one is accepted|Replay the recorded decision with a reference support label in the diagnostic scorer only|
|Localization and presentation|Internal answer correct but final text, citations or displayed values differ|Compare English and localized claim graphs, then render an independently verified dataset|

For each miss run single-stage substitutions from the frozen original and a cumulative replay in dependency order. Recompute downstream outputs and record which changes restore correctness. A single intervention may fail to fix multiple simultaneous faults. Retain every failed checkpoint. When comparable independent branches fail together, use the table order for the primary label and record others as co-failures. For negatives trace the first invalid support decision against the changed constraint, without injecting a fictitious gold answer. Store oracle outputs separately and exclude them from all production scores.

Log a trace through render → layout → extraction → projection → translation → candidate generation → rerank → expansion → verification → calculation → gate → localization → view. Replay failures replacing one stage at a time with gold parse, English question, candidates, ranking or evidence. Measure recovery and retain co-occurring faults. Review stratified false positives, false rejections and regressions, including source overlays. Never include oracle-assisted scores in the main comparison.

Engineering gates are zero broken citation pointers, zero cross-snapshot leaks, 100% exact serialization for legitimate abstentions, 100/100 distinct eligible renderer fixtures, 100/100 proper invalid-view responses and no critical accessibility failures. Proposed statistical targets are ≤5% upper false-answer bound on calibration, ≤10% false rejections on answerable custom items and ≤5 percentage points English-to-language gap. Label any missed or underpowered target explicitly. Promote an adapter only with positive lower paired bound versus frozen on the primary metric, no increase in observed false-answer rate and no language regression over two points. If tuning fails, report that result and keep frozen Patram. Do not claim superiority over the native reader unless the paired evidence supports it.

Save each run under var/runs/<id>/ with manifest.json, predictions.jsonl, traces.jsonl, scores.json, slices.csv, paired.csv, cost.json, failures/ and plots/. Public artifacts contain only rights-cleared aggregates and redacted examples. Generate report numbers from saved scores, never hard-code them into a video or write-up.
