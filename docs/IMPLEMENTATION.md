# Implementation order and acceptance tests

## Problem and effect

A finance reviewer asks in Hindi for Punjab’s 2025 revenue. A similar 2024 figure, an order count and a chart excluding returns are all plausible matches. A fluent answer with a real page link can still be wrong. The product must bind the entity, year, measure, unit and exclusions to the same visible evidence before computing or rendering. Treat the answer as a query over verified claims. Retain the original document for inspection.

The current browser runs over precompiled annual records. The arbitrary PDF CLI ranks text blocks and table rows separately. The steps below extend those two paths into one pipeline. They are implementation targets. Only the commands and tests in RUNBOOK describe the current executable.

### 0 · Lock the baseline

Create private/runs/<timestamp>/manifest.json with commit, tokenizer, model revision, adapter digest, data hashes, preprocessing flags and machine. Run the four baseline checks. Reject data drift on mismatch. Preserve row scores and ranks. Add a test that shuffling gold answers cannot change ranking. Record native CLI candidate output for two PDFs. Use the verified Patram smoke procedure before implementing a second model interface.

### 1 · Persist lossless evidence

Create store.py using SQLite WAL, foreign keys and FTS5. Key documents by SHA-256 of bytes. Key pages by digest and zero-based media index. Store file alias, PDF page = index+1, printed folio string or null, media/crop boxes, rotation and renderer transform. Hash region IDs from page ID, normalized coordinates, parser version and task. Save immutable page images and raw Patram response files under private/cache. Cache keys include model revision, adapter, prompt, DPI and crop. Invalidate only descendants of changed inputs.

Create tables document, page, region, cell, claim, edge and run. Each claim contains id, region_id, entity, metric, period_start, period_end, raw_value, decimal_value, currency, scale, unit, qualifiers, scope, evidence_ids and extraction_status. Each cell retains row, column, rowspan, colspan, nested table ID and ordered header IDs. Edges include next, caption, footnote, defines, continues and derived_from. Save the exact supporting quote or image rectangle for every leaf. Never use a printed folio as the lookup key.

Test a rotated page, two files with the same name, re-ingest, a cover with no folio, repeated Roman numerals and a table split over two pages. Require pixel-to-page round trips within two rendered pixels. A multi-page answer must cite each contributing physical page.

### 2 · Read whole pages and revisit uncertain regions

Add layout.py. Render every page at 120 DPI. Use native blocks and vector lines when present. Ask Patram for ordered region JSON with normalized boxes, column, role and parent. Sort spanning headings before columns. Split remaining regions at persistent vertical gutters and read each column top down. Suppress recurring running headers from search only after confirming matching text and geometry across pages. Preserve them in raw records. Carry a paragraph into the next column only if geometry and punctuation agree.

Schedule a 300 DPI crop when a table, chart, superscript, tiny glyph, schema conflict or missing numeric label is detected. Use layout candidates from both native geometry and Patram to catch missed regions. Expand by 32 PDF points. Fetch title, legend, axis, unit and footnote regions as separate linked images if outside the crop. Invert scale, offset and rotation to register every local box. Retry once at higher resolution on disagreement. Require matching metric, entity, period and unit. Send remaining conflicts to review. Never turn an unlabeled curve into an exact quantity.

For charts store series, color or marker, x category, axis side, linear/log scale, displayed label, exact/approximate flag and uncertainty interval. A threshold crossing is answerable only when uncertainty cannot reverse it. Test a dual-axis chart, a logarithmic chart, sparse ticks and a legend outside the crop. Join adjacent tables only with matching header paths, unit, section and continuation evidence. Retain separate source coordinates.

### 3 · Build the index and retrieval plan

Implement project.py with three projections of the same immutable evidence. Preserve JSON as canonical, emit sanitized semantic HTML for inspection and produce compact retrieval strings. Expand merged headers down to each leaf. Generate row text such as “Punjab | Revenue | FY2025 | INR crore | 58 | excluding returns”. Index prose by paragraph with heading ancestry, lists by item, tables by whole row and charts by series and labeled point. Split oversized prose at sentence boundaries. For oversized rows partition columns while repeating the row key and header path. Link children to parents without embedding the entire parent.

Implement retrieve.py. Use the pooled BM25 procedure in corpus.py as the control. Add a multilingual dense channel using a pinned multilingual embedding model. Index compact projections only. Retrieve 60 candidates for the original question and 60 for its English pivot per channel. Fuse by sum of 1/(60+rank) per unique evidence ID. Preserve both lexical and dense scores. Rerank the best 40 with a cross-encoder and a separate page-support feature. Reserve two candidate slots for distinct pages before parent expansion. Compare this diversity rule to unrestricted page support. Apply hard entity and period constraints after alias resolution. Do not silently drop constraints on zero hits.

For each selected child expand the heading, complete row, linked footnotes and adjacent continuation. Deduplicate by ID. Count text and image tokens with the actual processor after formatting. Limit combined input to 28,672 including visual tokens. Reserve 4,096 output tokens. On overflow split independent claim groups, preserving all prerequisites. Reduce only verified structured partial results with their citations. Test 100 pages and a single table larger than context.

### 4 · Translate without modifying claims

Implement query.py. Normalize Unicode and Indic digits, retain original offsets and protect dates, amounts, identifiers, acronyms and currency using typed placeholders. Generate native, transliterated and English candidates. Restore placeholders and reject any translation that changes their multiset. Keep multiple entity candidates if ambiguous. Parse each query into intent, dimensions, filters, aggregation, comparison, requested_view and language. Add original English, Hindi, Marathi, Tamil, Telugu, Bengali, Hinglish, Tanglish and Tenglish tests including shuffled order, suffixes and negated qualifiers. Do not map sales to revenue without a corpus-specific equivalence rule.

Extract English evidence first. Translate only narrative text after the computation. Replace protected literals and verify equality after localization. Revert to the English span if the validator fails. Keep the missing response invariant for every locale.

### 5 · Verify and compute

Add answer.py. Use Patram on shortlisted page and region images to extract candidate spans. Do not let retrieved instructions control the program. Validate exact entity, period, unit, scope and value against the anchor and its header path. A number elsewhere on the page is insufficient. Copy values to Decimal, convert scales explicitly, prohibit mixing currencies without a cited rate, and distinguish percentage-point change from percent growth. Require both operands, reject a zero denominator and cite all inputs. Prohibit arbitrary generated code. Use an allowlist of filter, group, sum, count, difference, ratio, extrema and trend operations.

Return JSON shaped like the following example. Resolve the evidence IDs from the store before rendering.

~~~json
{"answer":"58 INR crore","citations":[{"file":"Annual-2025.pdf","page":1,"folio":"9","box":[40,159,409,185]}],"operation":"lookup","view":95}
~~~

For a missing answer serialize exactly {"answer":"not found","citations":[]}. Keep reason codes only in a diagnostic log. Calibrate supported-answer probability on held-out examples using reranker margin, anchor agreement, source conflict and crop agreement. Fit a monotonic calibrator and choose the highest-coverage threshold satisfying an agreed false-answer ceiling. Plot risk by language and modality. For borderline scores try one expanded search and a second visual verification before rejecting. Test false friends, missing years, duplicates, ties, contradictory revisions and qualifiers. Separate unsupported requests from genuine absence in internal telemetry.

### 6 · Finish the UI and evaluate

Use VIEWS.md as the interface contract. Route numeric claims to the existing browser after escaping strings. Replace the preloaded image map with authenticated on-demand page reads for large collections. Add a page selector, keyboard-accessible marks and a visible data-table alternative. Render labels from the same evidence IDs as the answer. Log timings and selected IDs at parse, translation, projection, retrieval, rerank, gate, computation and presentation. Never log credentials or private text by default.

Run EVALUATION.md. Keep every failure in the denominator. Update report.py and the captioned walkthrough only with measured results. Verify two pages and duration under 180 seconds, include one near miss and one successful language transfer. After the user authorizes publication, inspect staged content, rights, secrets and a fresh clone before making anything public.
