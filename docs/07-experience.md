# 07 · Application behavior

## Screens and navigation

|Route|Layout and interaction|Required states|
|---|---|---|
|/library|Collection selector, source list with issuer, version, page count, processing status and last indexed time. Upload and batch retry. Search by title or ID.|Empty, duplicate, password-protected, queued, partial, failed, active, superseded and retired. Show exact page failures.|
|/ask/{collection}|Scope chips above a multiline question editor. Controls for language, view and source versions. Show past questions scoped to the collection.|Pending, cancelled, clarifying, processing unavailable, absent and answered. Preserve question on failure.|
|/answers/{id}|Summary with inline numbered citations, calculation disclosure, view, table and source pane. Clicking any evidence-bearing item selects its source.|Stable deep link with pinned snapshot. If access expires or the version is retired, remove cached images and show the reason.|
|/answers/{id}/sources|Full PDF viewer, physical page field, folio, overview/crop toggle, highlight list, original quote, header and note links.|Multiple evidence pages, unmatched folio, disputed evidence explanation, rotated page, unreadable overlay.|
|/runs/{id}|Authorized experiment view with configuration, per-stage latency, coverage, errors, sliced scores and prediction comparison.|No private page data in shared artifacts. Show sample sizes and missing metrics explicitly.|

## Interaction sequence

1. On upload show one progress row per file and stage. Announce progress via polite live region. Failed pages expose retry, not a global green success. Unfinished snapshots cannot be chosen as complete.
2. On submission freeze source scope and show interpreted filters. Let the user correct them. Stream progress events only. Cancellation stops future work and ignores late events by request ID. A new question never shows previous citations as its own.
3. Give the direct answer first with units, timeframe and exclusions. Display formula operands and confidence limitations on demand. A source citation reads “Annual Report · PDF p. 12 · printed 9”. Collapse duplicate labels while keeping distinct anchors. Selecting a computed result opens every operand in order.
4. Align visible highlights with the source's normalized page frame. Use one color for the primary region, another plus dashed outline for qualifiers. Include textual alternative and keyboard next/previous. Keep an overview thumbnail when inspecting a magnified crop. Fit the entire relevant table width when showing header context.
5. Show the chosen view, a short reason, an accessible data table and a searchable catalog grouped by family. Synonyms and numbers resolve to the same registry ID. Grey out incompatible styles with exact required fields. Permit user-supplied weights, targets or boundaries only with explicit origin labels. Never silently generate missing fields. Undo view changes independently of question history.
6. A view filter shows filtered counts and a reset action. Highlight-only interactions do not change calculations. Recalculation creates a new derived dataset and revises summary, formula, marks and source list atomically. Keep original answer available. A follow-up question cites its prior answer ID and runs verification again.
7. For absent evidence show only “not found” in the answer region, no graph, references or pseudo-score. Keep recovery controls outside the answer. A clarification offers concrete disambiguating options. A service error offers retry and a trace ID.

## Visual design and access

Use a restrained report workspace with a reading column and source column, 56/44 split above 1100 px. At 768–1099 px use resizable tabs. Below 768 px stack answer, chart, citation list and full-height source sheet. Support 320 px and 200% zoom. Avoid dashboard decoration. Reserve accent colors for interaction and semantic distinctions.

Use readable Noto script families, 16 px base body, 14 px minimum chart labels where space permits, 1.5 line height and tabular numerals. Format grouping with locale-aware rules, include source unit in axis and tooltip, preserve fiscal labels, never truncate significant digits without disclosure. Target WCAG 2.2 AA. Ensure text contrast ≥4.5:1 and graphical cues ≥3:1. Pair colors with labels, shapes or patterns. All functions must work with keyboard, touch, reduced motion and screen readers. Provide focus restoration and escape from overlays. Avoid hover-only data.

## Export

Support CSV for visible rows, JSON for typed evidence and formulas, SVG/PNG for visuals, and printable PDF for answer plus legend, notes and references. Always include scope, units, data timestamp, selected filters, query language and document version references. Provide a manifest from mark IDs to source anchors. Include original page images only with explicit export choice and permission. Sanitize CSV formula prefixes, disable SVG script and external references, bundle fonts legally and recheck access at download. Export tests compare values, mark counts and citations to the on-screen revision.
