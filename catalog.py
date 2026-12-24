"""Keep renderer inventory and data requirements synchronized with the browser."""
import json,re
from pathlib import Path
names=json.loads(Path('data/views.json').read_text())
active=json.loads(re.search(r'implemented=(\[.*?\])',Path('views.js').read_text(encoding='utf8')).group(1))
needs="""records with stable IDs
dimensions and additive measures
shared metric and comparable options
numeric grid and shared scale
ordered observations per entity
task, role, explicit R/A/C/I assignment
criterion, score, user-supplied weights summing to one
two categorical keys and record identity
two aligned versions with stable keys
term, explicit definition and page
category and value
category and value
category, series and value
ranked category and value
actual, target and ordered performance bands
category and value
same entity across two dates
two opposed measures on one scale
two dates and aligned entities
at least three dates and rankable values
nonnegative integer counts and icon scale
small set of nonnegative values
one ordered series
aligned ordered series
effective dates and level
one nonnegative series
additive aligned series
aligned nonnegative series and centered baseline
date and validated open/high/low/close
date and validated open/high/low/close
dense ordered values and band thresholds
full dates, missing-day semantics and values
additive parts of a nonzero total
additive parts of a nonzero total
categories and additive subgroups
positive group totals and shares
width totals and within-group shares
nonnegative parts and rounding policy
ordered additive contributions
ordered stages and comparable counts
individual numeric samples
samples and quartile rule
per-group samples and bandwidth
individual samples and collision layout
individual samples with reproducible jitter
numeric samples and bandwidth
ordered observations
samples and theoretical quantiles
estimate, lower and upper bound, interval type
sample distributions by group
paired observations
paired observations and nonnegative size
ordered paired observations
aligned samples and nonconstant series
multiple numeric fields on shared observation IDs
three to eight comparable dimensions
aligned multivariate observations
named dimensions and fixed glyph legend
explicit steps and directed transitions
steps, responsible roles and handoffs
typed events, tasks and gateways
source, destination and nonnegative weight
cohort, stage, category and weight
sender, receiver, event and order
initial state, transition, event and end state
steps, cycle time and wait time
supplier, input, process, output and customer
data source, transform, store and sink
positive leaf weights
acyclic parent IDs and weights
rooted hierarchy and weights
distance metric, linkage and observations
person or role with explicit manager
central topic and documented branches
source, target and relation type
directed edge weights and entity labels
ordered nodes and edges
shared node set and weighted edges
verified region keys, boundaries and rates
coordinates, coordinate system and magnitude
verified latitude and longitude
geolocated events and kernel radius
origin and destination coordinates
projected coordinates and bin size
licensed polygons and positive weights
sampled coordinates, continuous field and interpolation rule
task, start and end dates
dated events
track, milestone and date range
token frequencies and stoplist
term pairs, context window and frequency
document, page and cited record count
keyword offsets and neighboring tokens
entities, fields, key types and cardinality
one verified metric
current value, minimum and cap
completed value and positive target
ordered samples and valid control limits
positive category weights
two axis measures and explicit thresholds""".splitlines()
assert len(needs)==len(names)==100
text="""# View routing contract

The demo has %d numeric renderers, including simplified variants. Rows marked planned currently display the cited table. A route test checks rendering and fallback behavior. It does not establish graphical accuracy.

1. Resolve an explicit view ID or recognized name before automatic routing. Reject unsupported semantics without inventing missing dimensions. Offer the cited table and name the missing fields.
2. Default to a KPI for one value, bars for one year, a line for one entity over time and multiple lines for several entities. Preserve requested table views. Extend the planner with explicit role, process, location, hierarchy, distribution and text schemas before enabling those families.
3. Use a normalized mark record with label, value, unit, period, source IDs, operation and optional bounds. Every derived mark must resolve to every operand. Keep an accessible table and keyboard selection. Escape all document labels. Never evaluate generated JavaScript.
4. For every new renderer add one valid fixture, missing-field rejection, a conflicting-unit test, visual snapshot and click-to-page test. Check negative values, zero denominators, ties, long labels, small screens and color contrast. Map views require verified coordinates or boundaries. Role, process and relationship diagrams require explicit edges.
5. Current numeric simplifications include one-level treemap strips, numeric differences, a citation-count table, centered stacked ribbons and nonnegative cumulative waterfalls. Do not interpret illustrative plots as validated statistics. The current annual schema cannot describe legal redlines, arbitrary graph edges or geographic shapes.

|ID|Requested view|State|Required data|
|---:|---|---|---|
"""%len(active)
for i,(name,requirement) in enumerate(zip(names,needs),1):
    text+=f"|{i}|{name}|{'Demo' if i in active else 'Planned'}|{requirement}|\n"
Path('docs/VIEWS.md').write_text(text,encoding='utf8')
