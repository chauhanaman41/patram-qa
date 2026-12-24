# 04 · From PDF to inspectable evidence

## Ingestion and coordinate system

1. Check PDF signature, file limit, encryption, page bounds and renderer health in a resource-limited worker without outbound network. Ignore embedded JavaScript, links and embedded executables. Quarantine unreadable pages with explicit error codes. Never log the source text by default.
2. Save original bytes under a digest key. Enumerate every physical page, including covers and blanks. Preserve PDF labels separately from folios read from the page. A repeated printed “1” never changes the physical page ID.
3. Define the canonical frame as the visible CropBox after rotation, top-left origin, x right, y down, both in [0,1]. Save the library's PDF-to-display affine matrix, displayed width and height, raster scale, clip offset and any padding. Apply transforms to all polygon corners. A point on an unpadded crop at normalized (u,v) maps to ((leftPx+u*cropWidthPx)/pageWidthPx,(topPx+v*cropHeightPx)/pageHeightPx). Remove letterboxing first. Convert model grids to fractions only after verifying its actual coordinate convention on a known fixture. Round outward only when rendering final highlights.
4. Render at 120 DPI, collect native words, blocks, fonts, image boxes, vector lines and page labels independently. Run Patram page task on every page. Use overlapping tiles if pixel or visual-token caps are exceeded. Keep one low-resolution overview. Preserve raw response, confidence where available, transform and model identity.
5. Test rotations 0/90/180/270, negative CropBox origins, landscape, stacked scans, blank cover, Roman folios and tiny footnote regions. Require round-trip error ≤2 rendered pixels and a citation overlay that survives zoom, crop, rotation and export.

## Layout and reading order

Classify title, heading, paragraph, list item, header, footer, table, figure, chart, caption, legend, note and equation. Combine Patram boxes with native word and line proposals. Merge only matching roles with intersection-over-union ≥0.80 and matching normalized text, retaining both raw candidates. Preserve nested regions. Compare native columns and model order and flag conflicts.

Segment horizontal bands at spanning headings or graphics wider than 70% of the text area. Within each band detect whitespace gutters wider than 3% of page width persistent through 60% of the band's height. Sort columns by reading direction, then blocks top to bottom, excluding spanning objects already placed. Link captions by figure number before proximity. Headers and footers repeated at similar top/bottom positions on ≥60% of at least five pages are searchable as metadata, excluded from body embeddings. Keep unique qualifiers even in footer bands. Match superscripts to exact footnote markers in the same table, section or page. An unresolved marker blocks claims that depend on its scope.

Use typed follows edges across columns or pages when previous block ends mid-sentence, next block is compatible in typography and section, and neither is a heading. Preserve both underlying anchors. Stop cycles, duplicate text and spill into unrelated columns. Retain original line breaks for quotations. Index a joined form only after reversible dehyphenation.

## Detail pass and reconciliation

Trigger a 300 DPI crop on every table and chart, glyph height below 12 overview pixels, dense numbers, superscripts, conflict between independent parses or suspicious missing headers. Include geometry-detected regions even if the model missed them. Grow by 24 PDF points, clip to page, and separately attach the complete heading, caption, units, legend, axis and linked note images. Store where each came from. Send an overview plus crop when supported. Otherwise send a second request with a structured context packet and links to separately verified context. Do not include the overview's candidate number in the independent detail prompt.

For wide tables repeat stub columns and header bands on tiles. For tall tables cut between rows with two rows of overlap. For a single oversized row repeat the row key and partition columns. Dedupe overlapping detections by geometry, identity, header path and value. Never collapse equal values from different years. Preserve source page and transform for each tile.

Reconcile by entity, header path, period, unit, scale, exclusion and value. Accept exact agreement after reversible normalization. If page detail is unreadable, require independent crop confirmation against native text or another visual verification with position and header. On conflict recrop once at 400 DPI with broader context. Remaining conflicts become disputed. Store rejected interpretations in diagnostics only. Do not use a confidence score invented by a generative answer.

## Tables

- Construct an occupancy matrix from bounding lines and Patram cell spans. Keep zero-based origins and positive spans, rejecting overlapping ownership. Preserve blank cells, repeated headers and nested grids with independent IDs. Expand parent headings down to every leaf as references. Never overwrite the actual source cells.
- Resolve unit and scale in order from cell, column, row, table title, section, then document default. Contradictions require review. Parse Indian digit grouping, parentheses negatives, currency symbols, ranges, typed missing markers and percent signs. Keep raw typography. Example “₹1,25,000” becomes decimal 125000 INR. “—” remains missing unless a cited legend defines zero.
- Continue tables across pages only with compatible leaf headers, units, scope, section and an explicit continuation signal or verified row continuity. Keep each physical table and add continues edges. Remove repeated headers only from the analytical rows. Never count subtotals alongside their components. Verify totals within declared rounding precision and surface discrepancies.
- Build a deterministic row projection containing issuer, title, entity, metric paths, period, unit, values and note references. A concise summary is searchable auxiliary text. It cannot be an answer anchor.

## Charts

Identify plot bounds, type, x and y encodings, tick labels, zero baseline, scale type, axis side, currency, legend mapping, color, marker and notes. Extract printed labels first. Link every point to its series, label and source geometry. For stacked bars distinguish component from cumulative endpoint. Resolve dual axes by explicit legend or label match. Never infer a missing association from palette order alone.

For an unlabeled mark require two reliable ticks on the same axis plus an independent check tick. For a linear scale use v1+(p−p1)(v2−v1)/(p2−p1). For a log scale apply the formula in log space then invert. Reject nonpositive log ticks, broken axes, extrapolation and inconsistent check ticks. Carry at least ±2 pixels plus half the mark thickness and calibration residual into an uncertainty interval. Store as estimated. Exact-value requests must reject estimated-only answers. A trend or threshold claim is valid only when all admissible intervals preserve it. Verify uncertain comparisons with Patram using chart and legend crops. Include the supporting chart, not an unrelated paragraph.

## Projections and chunking

Freeze the canonical record before serializing. For each projection keep a separate map from projected character ranges to ordered leaf IDs and their context IDs. A flattened Markdown cell refers back to the entire merged header path. A nested table is a linked child with independent row keys. Never reconstruct coordinates, spans or units by reparsing Markdown. For each projected value test that following the map returns precisely the original leaf, ordered headers, notes, raw value and physical page. Reject publication of a projection with missing or ambiguous links.

Generate one searchable table description per logical table with title, issuer, row population, measure names and aliases, periods, units, scale and exclusions. Use only verified fields. Pair this with header-expanded rows and typed cells. For each chart index the caption, series names, axis bindings, period range, units, and verified point records. Add a trend or crossing phrase only if derived by the typed operators with sufficient observations and uncertainty checks. Retrieve descriptions as pointers to candidate children. Resolve back to the requested rows or chart evidence before answering. Keep geometry, HTML markup and serialized metadata out of the default embedding input.

|Projection|Construction|Use|
|---|---|---|
|Canonical JSON|Complete typed regions, cells, points, units, relations, transforms and raw anchors|Truth for reasoning and audit|
|Semantic HTML|Allowlisted table, caption, th, td, scope, headers, rowspan, colspan, nested table, figure and note elements. Escape all text.|Reader inspection and format ablation|
|Markdown|Heading path, paragraphs, flattened header paths, repeated table heading, linked notes and explicit missing markers|Readable export and controlled retrieval comparison|
|Search text|Deterministic field labels and values, exact codes retained, prose and chart summaries separate from metadata|BM25 and embeddings|

Use paragraph/list children of about 180–320 embedding tokens, splitting at sentence boundaries with one sentence overlap only on forced splits. Parent sections target 900–1,500 tokens, capped by verifier budget. Table children are complete row groups up to 320 tokens with header path repeated, plus optional individual metric facts. Chart children are one series plus point facts. Store the entire table or chart as a parent object. A child carries its own searchable context and direct parent IDs. Split oversized prose by clauses only after sentence splitting fails. Preserve span offsets and mark continuation. Never truncate a cell or number. Compare with fixed 256-token windows and 32-token overlap in guide 09.

Cache each derivative by source digest, physical page, crop geometry, model and adapter, prompt, processor, DPI and schema versions. On a change rerun descendants only. Verify claim and index counts before publishing a generation.

Before indexing a child, record all required context edges, including any governing exception in the following paragraph. When one cell or clause alone exceeds the embedding model limit, retain it intact as the source. Index multiple shorter locator passages with offsets and shared source ID. These passages cannot support claims independently. Reassemble the source and dependencies before verification or route to the tiled reader. Test an exception beyond the first embedding window and a numeric token at the split boundary.
