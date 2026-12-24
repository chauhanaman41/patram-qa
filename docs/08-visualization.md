# 08 · Evidence-driven visualization engine

The [catalog](views/README.md) is normative for IDs 1–100. Implement every row, including specialized diagrams. Each style has a distinct renderer or explicitly parameterized geometry. Do not count aliases, empty components, image prompts or generic tables as implementations.

## Data and rendering contracts

A Dataset includes immutable ID and digest, grain, coverage, source scope, row count, fields, rows, lineage and permissible transformations. Each field has key, semantic type, role, unit, scale, nullable, aggregation policy, precision, ordering, description and origin. Supported types are category, ordinal, integer, decimal, duration, timestamp, interval, text, location, polygon, node, edge, parent, event, quantile and relation. Every row contains a stable ID and field-level claim IDs. User-supplied assumptions have separate parameter IDs. Never pass raw PDF HTML, arbitrary formulas or executable specifications to a renderer.

A registry entry stores numeric ID, canonical name, aliases in supported languages, family, intents, required roles and counts, forbidden conditions, allowed transforms, parameter schema, eligible cardinality, renderer key, accessible summary template, export formats and test fixture ID. IDs are stable across releases. Use zero-padding for filenames only.

~~~json
{
  "id":17,"revision":1,"dataset_id":"ds7","dataset_digest":"example",
  "renderer":"comparison.dumbbell","bindings":{"category":"state","period":"year","value":"revenue"},
  "parameters":{"periods":[2024,2025],"unit":"INR crore","sort":"delta_desc"},
  "transforms":[{"op":"pair","keys":["state"],"order":"year"},{"op":"difference","later":2025,"earlier":2024}],
  "marks":[{"id":"m1","role":"connector","row_ids":["r24","r25"],"claim_ids":["c24","c25"]}],
  "summary":"Revenue by state across two years","warnings":[]
}
~~~

The backend validates bindings and produces all analytical derivatives. The frontend owns geometry, hit testing, accessible text and visual layout. Recheck manifest revision and dataset digest before drawing. No silent client-side aggregation. For large selections store an immutable membership predicate plus a digest and resolve exact rows server-side.

## Routing algorithm

1. Extract an explicit request from a UI selection, numeric ID or unambiguous language alias using longest phrase matching. Latest explicit instruction wins. Ask if mutually incompatible views are simultaneously requested. Comparisons requested side by side can use two independent plans over the same dataset.
2. Bind fields by semantic role, never by column position alone. Validate units, population, time order, aggregation, minimum sample size, exclusions and required anchors. Reject incomplete support. A legal explicit request wins even if another style scores higher. Return missing inputs and compatible alternatives when it is invalid. Keep the supported answer.
3. For automatic choice first classify intent using guide 05, then select eligible catalog entries. Score 50 for exact intent or 25 for related intent, 20 for a natural grain without reshaping, 15 for matching preferred cardinality, 10 for a view that fits the viewport and 5 for a recently chosen compatible style. Subtract 25 for required pagination and 20 for a disclosed aggregation. Tie-break by the priority list below then numeric ID. Log candidates, scores and exclusions. With no clear visual benefit return concise prose and citations. Do not force a chart for a simple clause answer.
4. For automatic choices favor 95 for one KPI, 1 for heterogeneous records, 2 for rollups, 3 for feature comparisons, 9 for version changes, 11 or 12 for ranking, 17 for paired gaps, 23 or 24 for time, 33 for up to five true parts, 36 for share comparisons, 41 for a distribution, 51 for associations, 59 for process, 69 for hierarchical magnitude, 75 for relationships, 79 for geographic rates, 81 for locations, 87 for schedules and 93 for keyword context. More specific intent such as OHLC or RACI takes precedence. Default to a table when values must be read exactly.
5. Complex or easily misleading styles require explicit matching intent or selection. This includes 7, 18, 21, 22, 28–31, 37, 43, 46, 48, 50, 55–58, 61, 72, 76, 82, 84–86, 90, 96, 98 and 100. An inferred request for a generic chart does not qualify.

## Shared rendering policy

- Use semantic HTML for tables and D3 scales/shapes with SVG for normal charts. Switch dense point/edge layers above 2,000 marks to Canvas with a spatial index and accessible virtual table. Use WebGL only after parity tests. Use ELK for directed layouts, bpmn-js for formal process semantics and MapLibre for local geographic layers. Fix layout seeds and persist computed node positions for repeatable exports.
- Quantitative bars and areas include zero. Use a labeled divergence midpoint for signed scales. Line axes may zoom if disclosed. Label both axes, exact domain, missing bins, source precision and transformations. No dual-axis overlays by default. Preserve unknown values as gaps and distinct hatch. Use consistent entity colors within a session. Default categorical palette #0072B2, #D55E00, #009E73, #6A51A3, #8C510A, #374151 with shape or pattern redundancy. Use perceptually ordered sequential and zero-centered divergent scales.
- Recommend horizontal labels above 14 characters, small multiples above six series, and pagination above 30 bars. Keep full membership and ordering in the table. Never combine into Other without showing its membership. No unclipped overlap or unreadable labels. Use straight connectors unless smoothing is requested and justified. Do not imply intermediate observations.
- Validate totals before shares, disjoint categories before stacking, time grain before trends, normalization weights before scores and consistent projections before maps. Use type-7 sample quantiles with linear interpolation at (n−1)p. Use sample standard deviation with n−1. Document all bandwidth, binning and threshold choices. Declared samples and estimates must stay labeled.
- Every mark, text cell, link, band, icon, bin, inferred statistic or transformed path resolves to its support. A click on a derived mark opens the formula and all contributing anchors. Brush and cross-filter only within the pinned dataset. Tooltips include raw label, formatted and exact value, unit, period, qualifiers and source count. Keyboard selection must reach equivalent detail.

## Test obligations per ID

Provide a valid fixture exercising the named distinction, a missing-field fixture, a conflicting-grain or invalid-unit fixture, an automatic or explicit intent routing test, a deterministic transform assertion, a chart-specific geometry assertion, a click-to-source test, keyboard and screen-reader tests, export parity, and desktop/mobile snapshots. Check empty, singleton, ties, zeros, negatives, long Indic labels, extreme scales and nulls where applicable. For graph or map inputs replace numeric edge cases with cycles, disconnected nodes, invalid coordinates and unjoined areas. Test the exact oracle in the catalog plus a second real-document example. The registry must fail CI on any ID gap, duplicate, unbound renderer, placeholder or unsupported positive fixture.
