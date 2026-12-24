# 05 · Retrieval, computation and answer policy

## Validated query plan

Parse the question into intent, entities, metric paths, periods, unit, jurisdiction, versions, exclusions, desired language, grouping, order, operator, requested view and comparison scope. Each slot stores original offsets, normalized form, confidence source and alternatives. Keep explicit filters distinct from inferred defaults. Use a typed plan with no executable strings.

~~~json
{
  "intent":"compare","entities":["Punjab","Kerala"],"metric":"revenue",
  "periods":[{"label":"FY2025","calendar":"issuer"}],"unit":"INR crore",
  "filters":[{"field":"scope","op":"eq","value":"domestic"}],
  "group_by":["entity"],"operation":"lookup","locale":"hi",
  "required_coverage":"all_requested","requested_view":11
}
~~~

For follow-ups inherit only the prior validated scope and snapshot. Resolve “same year” from the prior period, never the calendar clock. Explicit new filters override inherited ones. If two plausible issuers, calendars or references change the result, ask one clarifying question. A missing requested entity is a negative query, never permission to pick a similar entity.

## Indian-language handling

1. Preserve the raw request. Build a second normalized representation with Unicode normalization, script-aware segmentation, standardized spaces and digits, casefolded Latin and a reversible character map. Keep original acronyms and exact full strings for search. Do not stem codes.
2. Detect language per span. Protect figures, dates, ranges, fiscal prefixes, signs, currency, units, codes, quoted terms and known entity aliases with unique placeholders. For Latin-script code mixing detect Indic words using transliteration candidates and context. Retain the original as one retrieval channel.
3. Produce at most three distinct search variants comprising original, English pivot and canonical/transliterated alternative. Translate with IndicTrans2 after placeholder protection. Require identical placeholder multisets and semantic polarity. Drop invalid rewrites, log the failure and retain exact constraints. For ambiguous terms search multiple senses and clarify if conflicting. Maintain a versioned glossary scoped to issuer and document family.
4. Examples for parity tests include “पंजाब का FY2025 राजस्व”, “Punjab ka FY2025 revenue”, “பஞ்சாப் FY2025 வருவாய்”, “Punjab FY2025 varuvai”, “పంజాబ్ FY2025 ఆదాయం”, “Punjab FY2025 aadayam”, “পাঞ্জাবের FY2025 রাজস্ব” and “पंजाबचा FY2025 महसूल”. Review translations with fluent speakers. Match the same English evidence IDs across variants.
5. Compose verified English claims, protect literals and citation keys again, translate prose and restore slots. Check equality of values, units, entity IDs, signs, negation and citations. Retry once, then show the verified English wording with a localization notice. Never translate the missing-answer sentinel.

### Inflection, code mixing and exact identifiers

Implement morphology.py as a reversible lookup step. Store each alias with language, script, canonical entity or metric ID, issuer scope, surface form, reviewed inflections, provenance and glossary revision. Build a longest-match index over grapheme boundaries. Resolve exact surface forms before trying a reviewed suffix or postposition rule. Allow a derived stem only when it maps to a unique in-scope glossary entry and its observed ending is valid for that entry. Never strip endings from arbitrary words. Keep unknown and ambiguous spans in the original retrieval channel. Do not change the original offsets. A candidate stem expands recall and cannot by itself satisfy an entity check.

Test Hindi “पंजाब में”, Marathi “पंजाबचा”, Bengali “পাঞ্জাবের”, Tamil “பஞ்சாபில்” and Telugu “పంజాబ్‌లో” against the same Punjab ID. Pair each with a distinct place or metric that shares a prefix. Test native digits, zero-width characters and Latin–Indic switches inside a span. Review each variant with a fluent speaker. Within the three-variant limit, pack alternative aliases as weighted lexical synonyms in the canonical channel. Do not generate an unrestricted cross-product.

For Hinglish, Tanglish and Tenglish, preserve Latin acronyms, tickers and quoted policy names before transliteration. Generate transliterations only for uncertain language spans. Recover an omitted acronym only from a verified scoped alias or an explicit full-name definition in the source. If more than one policy fits and the results differ, ask for clarification. Do not guess an absent policy or convert a transliteration candidate into a hard filter.

Index original exact tokens plus separate normalized lookup keys for Unicode digits, punctuation variants, dates and units. Preserve leading zeros, hyphens, slash-separated fiscal labels, case-sensitive symbols and signs. Match identifiers as complete tokens. For “AB-007”, “AB-07” and “AB-007A” must remain distinct even when an analyzer splits punctuation. Keep amounts, years and codes in separate typed fields. Never apply a common numeric normalization across all three. Query exact required fields independently of the dense shortlist. Before the top-40 cutoff retain the best eligible exact hit per explicit operand, replacing the lowest nonreserved hit when necessary. Partition plans with more operands than available slots. Require the correct record-level binding after expansion.

On pivot and answer translation, compare typed relationships as well as literal token sets. Preserve who did what to whom, operand order, inequalities, effective date, exception scope and negation. A translation that swaps recipients or changes “at most” to “at least” fails even with identical entities and numbers. If the original intent remains ambiguous after discarding a rewrite, clarify. If localized output fails validation, use the verified English wording.

## Retrieval algorithm

1. Pin snapshot and authorized scope. Search exact identifiers and dates as keyword fields plus BM25 on title^3, header path^2, entity aliases^2 and body^1. Start k1=1.2, b=0.75. Dense index compact search text with normalized BGE-M3 vectors and cosine similarity. Exact IDs and version filters are hard constraints when reliable. A parent containing a requested year cannot authorize an unrelated row.
2. Fetch 60 lexical and 60 dense hits per variant. Merge duplicate chunk IDs by reciprocal rank fusion, summing 1/(60+rank) over lists with rank starting at 1. Normalize duplicate variants away. Sort ties by immutable chunk ID. Retain raw ranks, variants and channels.
3. Rerank the top 40 fused candidates with the multilingual cross-encoder over question plus heading, row/point text and qualifier. Use its descending score, then fusion, then ID. For the page-support experiment add one third of the sum of the page's best three nonnegative normalized scores, zero-padding missing members. Keep this feature disabled by default until the ablation passes. Reserve candidates for each explicit operand and document version. Preserve two distinct pages where eligible.
4. Expand the best 12 children into unique evidence groups. Add only necessary parent paragraphs, complete header paths, title, labels, adjacent continuations, unit and footnotes. Keep negative or contradictory candidates separate. For arithmetic retrieve each operand independently. For counts, maxima, all rows, distributions and pivots enumerate the complete filtered typed set via parameterized SQL. Never compute a global statistic from top-k retrieval. If completeness cannot be established, clarify scope or return an incomplete-processing error.
5. Count actual processor tokens including all images, chat wrappers and task instructions. Input cap 28,672. Output reserve 4,096. Prefer full evidence groups. Partition by claim or table row family if necessary, duplicate dependencies and merge by ID. No clipped context. For an oversized group use higher magnification tiles with repeated headers. Verify at most six groups per interactive pass, then rescue once with alternate aliases, neighbor pages, fresh crop or expanded lexical depth 120. Batched complete-set queries run asynchronously without the interactive cap.
6. Patram reads supporting page and region images independently of the proposed answer. Validate extracted tuple against row, label, entity, period, unit and qualifiers. Check quote offsets and visual geometry. Contradictory answers from equally applicable versions require clarification or a documented version rule. A later publication wins only for an explicit latest/restated request.

## Execution and evidence

Allowed nodes are select, filter, project, distinct, join, group, count, sum, min, max, mean, weighted_mean, median, quantile, difference, ratio, growth, rank, sort, trend, compare, diff and the visualization transforms in guide 08. Compile named fields and typed predicates to parameterized operations. Reject unregistered expressions, many-to-many joins without declared grain, duplicate components and unbounded recursion. Every node stores contributing row IDs and formula. A narrative sentence has one or more atomic claims, each with its own support.

|Operation|Required semantics|
|---|---|
|Money and scales|Use Decimal strings. Lakh = 100000, crore = 10000000. Convert only compatible units. Currency changes require date and cited exchange rate. Keep the input precision until final formatting.|
|Difference and growth|Later minus earlier. Percent growth is 100 × difference / earlier for positive baseline. Zero or negative baseline requires an explicit policy or use signed difference only with a clear label. A change from 10% to 12% is 2 percentage points.|
|Ratio or weighted mean|Require denominator and compatible populations. Zero denominator is undefined. Weighted mean divides sum of products by sum of valid nonnegative weights. Do not average percentages across unequal populations.|
|Rank and trend|Use dense ranks and show ties. Sort by comparable dates. Preserve missing intervals. Strict increase requires every adjacent comparison to be supported. Distinguish endpoint change from monotonic trend.|
|Text and legal clauses|Quote the controlling text and cite linked exceptions. Distinguish effective dates from publication dates. A missing clause in a retrieved excerpt cannot prove its absence in the whole collection.|
|Version comparison|Align by stable object or clause ID, then headings and verified similarity. Mark insertions, deletions, moves and edits. Never treat a failed parse as a deletion.|

## Verification and abstention

Hard gate each claim before statistical scoring. Required slots must match, evidence must resolve on the chosen page, all calculation operands must be supported, no unresolved scope conflict may remain, and visual estimates must meet the request's precision. A hard failure can trigger a single rescue but cannot be overridden by similarity.

Fit a logistic support model using held-out calibration data with reranker score, margin against conflicting candidates, exact-slot coverage, parser agreement, verification result, evidence completeness and modality. Calibrate out-of-fold probabilities with isotonic regression when sample size permits. Choose the maximum-coverage threshold whose one-sided 95% upper false-answer bound satisfies guide 09. For sparse slices retain the shared threshold and report uncertainty. Rescue a hard-valid candidate within 0.10 below threshold once. Persist features and threshold version. Never substitute an arbitrary cut-off if the calibration artifact is missing.

Return supported claims only after recomputing formulas and checking every pointer. For a required multi-part answer all members must pass. When complete processing finds insufficient support, emit exactly the missing body in guide 03 with no citations or visual. For an explicit unavailable visualization preserve the valid answer and explain missing fields. Store diagnostic codes separately, including parse, translation, chunk, candidate, rank, scope, verification, computation, localization and renderer.
