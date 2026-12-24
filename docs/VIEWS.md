# View routing contract

The demo has 43 numeric renderers, including simplified variants. Rows marked planned currently display the cited table. A route test checks rendering and fallback behavior. It does not establish graphical accuracy.

1. Resolve an explicit view ID or recognized name before automatic routing. Reject unsupported semantics without inventing missing dimensions. Offer the cited table and name the missing fields.
2. Default to a KPI for one value, bars for one year, a line for one entity over time and multiple lines for several entities. Preserve requested table views. Extend the planner with explicit role, process, location, hierarchy, distribution and text schemas before enabling those families.
3. Use a normalized mark record with label, value, unit, period, source IDs, operation and optional bounds. Every derived mark must resolve to every operand. Keep an accessible table and keyboard selection. Escape all document labels. Never evaluate generated JavaScript.
4. For every new renderer add one valid fixture, missing-field rejection, a conflicting-unit test, visual snapshot and click-to-page test. Check negative values, zero denominators, ties, long labels, small screens and color contrast. Map views require verified coordinates or boundaries. Role, process and relationship diagrams require explicit edges.
5. Current numeric simplifications include one-level treemap strips, numeric differences, a citation-count table, centered stacked ribbons and nonnegative cumulative waterfalls. Do not interpret illustrative plots as validated statistics. The current annual schema cannot describe legal redlines, arbitrary graph edges or geographic shapes.

|ID|Requested view|State|Required data|
|---:|---|---|---|
|1|Standard Summary Table|Demo|records with stable IDs|
|2|Pivot Table|Demo|dimensions and additive measures|
|3|Comparison Matrix|Demo|shared metric and comparable options|
|4|Heatmap Table|Demo|numeric grid and shared scale|
|5|Sparkline Table|Demo|ordered observations per entity|
|6|RACI / Responsibility Matrix|Planned|task, role, explicit R/A/C/I assignment|
|7|Decision Matrix (Weighted Scoring)|Planned|criterion, score, user-supplied weights summing to one|
|8|Cross-Tabulation (Contingency Table)|Demo|two categorical keys and record identity|
|9|Diff / Redline Table|Demo|two aligned versions with stable keys|
|10|Glossary / Entity Index Table|Planned|term, explicit definition and page|
|11|Vertical Bar Chart|Demo|category and value|
|12|Horizontal Bar Chart|Demo|category and value|
|13|Grouped (Clustered) Bar Chart|Demo|category, series and value|
|14|Lollipop Chart|Demo|ranked category and value|
|15|Bullet Chart|Planned|actual, target and ordered performance bands|
|16|Dot Plot (Cleveland Dot Plot)|Demo|category and value|
|17|Dumbbell Chart|Demo|same entity across two dates|
|18|Paired Bar Chart (Tornado Chart)|Planned|two opposed measures on one scale|
|19|Slopegraph|Demo|two dates and aligned entities|
|20|Bump Chart|Demo|at least three dates and rankable values|
|21|Pictorial Unit Chart (Isotype)|Demo|nonnegative integer counts and icon scale|
|22|Radial / Circular Bar Chart|Demo|small set of nonnegative values|
|23|Line Chart|Demo|one ordered series|
|24|Multi-Line Chart|Demo|aligned ordered series|
|25|Step Line Chart|Demo|effective dates and level|
|26|Area Chart|Demo|one nonnegative series|
|27|Stacked Area Chart|Demo|additive aligned series|
|28|Streamgraph|Demo|aligned nonnegative series and centered baseline|
|29|Candlestick Chart|Planned|date and validated open/high/low/close|
|30|OHLC Bar Chart|Planned|date and validated open/high/low/close|
|31|Horizon Chart|Planned|dense ordered values and band thresholds|
|32|Calendar Heatmap|Planned|full dates, missing-day semantics and values|
|33|Pie Chart|Demo|additive parts of a nonzero total|
|34|Donut Chart|Demo|additive parts of a nonzero total|
|35|Stacked Bar Chart|Demo|categories and additive subgroups|
|36|100% Normalized Stacked Bar|Demo|positive group totals and shares|
|37|Marimekko (Mekko) Chart|Demo|width totals and within-group shares|
|38|Waffle Chart|Demo|nonnegative parts and rounding policy|
|39|Waterfall Chart|Demo|ordered additive contributions|
|40|Funnel Chart|Planned|ordered stages and comparable counts|
|41|Histogram|Demo|individual numeric samples|
|42|Box-and-Whisker Plot|Demo|samples and quartile rule|
|43|Violin Plot|Planned|per-group samples and bandwidth|
|44|Beeswarm Plot|Planned|individual samples and collision layout|
|45|Strip Plot (Jittered)|Demo|individual samples with reproducible jitter|
|46|Density (KDE) Plot|Planned|numeric samples and bandwidth|
|47|Cumulative Distribution Function (CDF)|Demo|ordered observations|
|48|Q-Q Plot|Planned|samples and theoretical quantiles|
|49|Error Bar Chart|Planned|estimate, lower and upper bound, interval type|
|50|Ridgeline Plot (Joyplot)|Planned|sample distributions by group|
|51|Scatter Plot|Demo|paired observations|
|52|Bubble Chart|Planned|paired observations and nonnegative size|
|53|Connected Scatter Plot|Demo|ordered paired observations|
|54|Correlation Matrix Heatmap|Demo|aligned samples and nonconstant series|
|55|Scatter Plot Matrix (SPLOM)|Planned|multiple numeric fields on shared observation IDs|
|56|Radar (Spider) Chart|Demo|three to eight comparable dimensions|
|57|Parallel Coordinates Plot|Demo|aligned multivariate observations|
|58|Glyph / Chernoff-Style Multivariate Plot|Planned|named dimensions and fixed glyph legend|
|59|Flowchart|Planned|explicit steps and directed transitions|
|60|Swimlane Diagram|Planned|steps, responsible roles and handoffs|
|61|BPMN Diagram|Planned|typed events, tasks and gateways|
|62|Sankey Diagram|Planned|source, destination and nonnegative weight|
|63|Alluvial Diagram|Planned|cohort, stage, category and weight|
|64|Sequence Diagram|Planned|sender, receiver, event and order|
|65|State Machine / State Transition Diagram|Planned|initial state, transition, event and end state|
|66|Value Stream Map|Planned|steps, cycle time and wait time|
|67|SIPOC Diagram|Planned|supplier, input, process, output and customer|
|68|Data Flow Diagram (DFD)|Planned|data source, transform, store and sink|
|69|Treemap|Demo|positive leaf weights|
|70|Sunburst Chart|Planned|acyclic parent IDs and weights|
|71|Icicle Chart|Planned|rooted hierarchy and weights|
|72|Dendrogram|Planned|distance metric, linkage and observations|
|73|Organization Chart|Planned|person or role with explicit manager|
|74|Mind Map|Planned|central topic and documented branches|
|75|Network / Node-Link Graph|Planned|source, target and relation type|
|76|Chord Diagram|Planned|directed edge weights and entity labels|
|77|Arc Diagram|Planned|ordered nodes and edges|
|78|Adjacency Matrix|Planned|shared node set and weighted edges|
|79|Choropleth Map|Planned|verified region keys, boundaries and rates|
|80|Proportional Symbol Map|Planned|coordinates, coordinate system and magnitude|
|81|Point / Pin Map|Planned|verified latitude and longitude|
|82|Heat / Density Map|Planned|geolocated events and kernel radius|
|83|Flow / Origin-Destination Map|Planned|origin and destination coordinates|
|84|Hexbin / Grid Map|Planned|projected coordinates and bin size|
|85|Cartogram|Planned|licensed polygons and positive weights|
|86|Isopleth / Contour Map|Planned|sampled coordinates, continuous field and interpolation rule|
|87|Gantt Chart|Planned|task, start and end dates|
|88|Milestone Timeline|Planned|dated events|
|89|Swimlane Roadmap|Planned|track, milestone and date range|
|90|Word Cloud|Planned|token frequencies and stoplist|
|91|Phrase Net / Co-Occurrence Graph|Planned|term pairs, context window and frequency|
|92|Document Heat / Citation Map|Demo|document, page and cited record count|
|93|Concordance / KWIC Strip|Planned|keyword offsets and neighboring tokens|
|94|Entity-Relationship (ER) Diagram|Planned|entities, fields, key types and cardinality|
|95|KPI Scorecard / Stat Card|Demo|one verified metric|
|96|Gauge / Dial Chart|Planned|current value, minimum and cap|
|97|Progress Bar / Ring|Planned|completed value and positive target|
|98|Control Chart (SPC)|Planned|ordered samples and valid control limits|
|99|Pareto Chart|Demo|positive category weights|
|100|Quadrant / 2×2 Matrix|Planned|two axis measures and explicit thresholds|
