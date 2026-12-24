import { buildCompanionTable } from "./accessibility.js";
import * as cmp from "./renderers/comparison.js";
import * as dist from "./renderers/distribution.js";
import * as flow from "./renderers/flow.js";
import * as geo from "./renderers/geo.js";
import * as kpi from "./renderers/kpi.js";
import * as multi from "./renderers/multivariate.js";
import * as parts from "./renderers/parts.js";
import * as tables from "./renderers/tables.js";
import * as text from "./renderers/text.js";
import * as time from "./renderers/time.js";
import * as tree from "./renderers/tree.js";
import type { RenderInput, RenderOutput, ViewRendererFn } from "./types.js";

/** Complete 100-view renderer binding table (zero placeholders, zero fallbacks). */
export const RENDERER_MAP: Readonly<Record<number, { renderer: string; name: string; fn: ViewRendererFn }>> = {
  1: { renderer: "tables.summary", name: "Standard Summary Table", fn: tables.renderSummaryTable },
  2: { renderer: "tables.pivot", name: "Pivot Table", fn: tables.renderPivotTable },
  3: { renderer: "tables.comparison_matrix", name: "Comparison Matrix", fn: tables.renderComparisonMatrix },
  4: { renderer: "tables.heatmap_table", name: "Heatmap Table", fn: tables.renderHeatmapTable },
  5: { renderer: "tables.sparkline_table", name: "Sparkline Table", fn: tables.renderSparklineTable },
  6: { renderer: "tables.raci", name: "RACI / Responsibility Matrix", fn: tables.renderRaciTable },
  7: { renderer: "tables.decision_matrix", name: "Decision Matrix (Weighted Scoring)", fn: tables.renderDecisionMatrix },
  8: { renderer: "tables.crosstab", name: "Cross-Tabulation (Contingency Table)", fn: tables.renderCrossTabTable },
  9: { renderer: "tables.redline", name: "Diff / Redline Table", fn: tables.renderRedlineTable },
  10: { renderer: "tables.glossary", name: "Glossary / Entity Index Table", fn: tables.renderGlossaryTable },
  11: { renderer: "comparison.vertical_bar", name: "Vertical Bar Chart", fn: cmp.renderVerticalBar },
  12: { renderer: "comparison.horizontal_bar", name: "Horizontal Bar Chart", fn: cmp.renderHorizontalBar },
  13: { renderer: "comparison.grouped_bar", name: "Grouped (Clustered) Bar Chart", fn: cmp.renderGroupedBar },
  14: { renderer: "comparison.lollipop", name: "Lollipop Chart", fn: cmp.renderLollipop },
  15: { renderer: "comparison.bullet", name: "Bullet Chart", fn: cmp.renderBullet },
  16: { renderer: "comparison.dot_plot", name: "Dot Plot (Cleveland Dot Plot)", fn: cmp.renderDotPlot },
  17: { renderer: "comparison.dumbbell", name: "Dumbbell Chart", fn: cmp.renderDumbbell },
  18: { renderer: "comparison.tornado", name: "Paired Bar Chart (Tornado Chart)", fn: cmp.renderTornado },
  19: { renderer: "comparison.slopegraph", name: "Slopegraph", fn: cmp.renderSlopegraph },
  20: { renderer: "comparison.bump", name: "Bump Chart", fn: cmp.renderBump },
  21: { renderer: "comparison.isotype", name: "Pictorial Unit Chart (Isotype)", fn: cmp.renderIsotype },
  22: { renderer: "comparison.radial_bar", name: "Radial / Circular Bar Chart", fn: cmp.renderRadialBar },
  23: { renderer: "time.line", name: "Line Chart", fn: time.renderLineChart },
  24: { renderer: "time.multi_line", name: "Multi-Line Chart", fn: time.renderMultiLine },
  25: { renderer: "time.step_line", name: "Step Line Chart", fn: time.renderStepLine },
  26: { renderer: "time.area", name: "Area Chart", fn: time.renderArea },
  27: { renderer: "time.stacked_area", name: "Stacked Area Chart", fn: time.renderStackedArea },
  28: { renderer: "time.streamgraph", name: "Streamgraph", fn: time.renderStreamgraph },
  29: { renderer: "time.candlestick", name: "Candlestick Chart", fn: time.renderCandlestick },
  30: { renderer: "time.ohlc", name: "OHLC Bar Chart", fn: time.renderOHLC },
  31: { renderer: "time.horizon", name: "Horizon Chart", fn: time.renderHorizon },
  32: { renderer: "time.calendar_heatmap", name: "Calendar Heatmap", fn: time.renderCalendarHeatmap },
  33: { renderer: "parts.pie", name: "Pie Chart", fn: parts.renderPie },
  34: { renderer: "parts.donut", name: "Donut Chart", fn: parts.renderDonut },
  35: { renderer: "parts.stacked_bar", name: "Stacked Bar Chart", fn: parts.renderStackedBar },
  36: { renderer: "parts.stacked_bar_100", name: "100% Normalized Stacked Bar", fn: parts.renderStackedBar100 },
  37: { renderer: "parts.marimekko", name: "Marimekko (Mekko) Chart", fn: parts.renderMarimekko },
  38: { renderer: "parts.waffle", name: "Waffle Chart", fn: parts.renderWaffle },
  39: { renderer: "parts.waterfall", name: "Waterfall Chart", fn: parts.renderWaterfall },
  40: { renderer: "parts.funnel", name: "Funnel Chart", fn: parts.renderFunnel },
  41: { renderer: "distribution.histogram", name: "Histogram", fn: dist.renderHistogram },
  42: { renderer: "distribution.boxplot", name: "Box-and-Whisker Plot", fn: dist.renderBoxplot },
  43: { renderer: "distribution.violin", name: "Violin Plot", fn: dist.renderViolin },
  44: { renderer: "distribution.beeswarm", name: "Beeswarm Plot", fn: dist.renderBeeswarm },
  45: { renderer: "distribution.strip", name: "Strip Plot (Jittered)", fn: dist.renderStrip },
  46: { renderer: "distribution.kde", name: "Density (KDE) Plot", fn: dist.renderKDE },
  47: { renderer: "distribution.cdf", name: "Cumulative Distribution Function (CDF)", fn: dist.renderCDF },
  48: { renderer: "distribution.qq", name: "Q-Q Plot", fn: dist.renderQQ },
  49: { renderer: "distribution.error_bar", name: "Error Bar Chart", fn: dist.renderErrorBar },
  50: { renderer: "distribution.ridgeline", name: "Ridgeline Plot (Joyplot)", fn: dist.renderRidgeline },
  51: { renderer: "multivariate.scatter", name: "Scatter Plot", fn: multi.renderScatter },
  52: { renderer: "multivariate.bubble", name: "Bubble Chart", fn: multi.renderBubble },
  53: { renderer: "multivariate.connected_scatter", name: "Connected Scatter Plot", fn: multi.renderConnectedScatter },
  54: { renderer: "multivariate.correlation_matrix", name: "Correlation Matrix Heatmap", fn: multi.renderCorrelationMatrix },
  55: { renderer: "multivariate.splom", name: "Scatter Plot Matrix (SPLOM)", fn: multi.renderSPLOM },
  56: { renderer: "multivariate.radar", name: "Radar (Spider) Chart", fn: multi.renderRadar },
  57: { renderer: "multivariate.parallel_coords", name: "Parallel Coordinates Plot", fn: multi.renderParallelCoords },
  58: { renderer: "multivariate.glyph", name: "Glyph / Chernoff-Style Multivariate Plot", fn: multi.renderGlyph },
  59: { renderer: "flow.flowchart", name: "Flowchart", fn: flow.renderFlowchart },
  60: { renderer: "flow.swimlane", name: "Swimlane Diagram", fn: flow.renderSwimlane },
  61: { renderer: "flow.bpmn", name: "BPMN Diagram", fn: flow.renderBPMN },
  62: { renderer: "flow.sankey", name: "Sankey Diagram", fn: flow.renderSankey },
  63: { renderer: "flow.alluvial", name: "Alluvial Diagram", fn: flow.renderAlluvial },
  64: { renderer: "flow.sequence", name: "Sequence Diagram", fn: flow.renderSequence },
  65: { renderer: "flow.state_machine", name: "State Machine / State Transition Diagram", fn: flow.renderStateMachine },
  66: { renderer: "flow.value_stream", name: "Value Stream Map", fn: flow.renderValueStream },
  67: { renderer: "flow.sipoc", name: "SIPOC Diagram", fn: flow.renderSIPOC },
  68: { renderer: "flow.dfd", name: "Data Flow Diagram (DFD)", fn: flow.renderDFD },
  69: { renderer: "tree.treemap", name: "Treemap", fn: tree.renderTreemap },
  70: { renderer: "tree.sunburst", name: "Sunburst Chart", fn: tree.renderSunburst },
  71: { renderer: "tree.icicle", name: "Icicle Chart", fn: tree.renderIcicle },
  72: { renderer: "tree.dendrogram", name: "Dendrogram", fn: tree.renderDendrogram },
  73: { renderer: "tree.org_chart", name: "Organization Chart", fn: tree.renderOrgChart },
  74: { renderer: "tree.mind_map", name: "Mind Map", fn: tree.renderMindMap },
  75: { renderer: "tree.network", name: "Network / Node-Link Graph", fn: tree.renderNetwork },
  76: { renderer: "tree.chord", name: "Chord Diagram", fn: tree.renderChord },
  77: { renderer: "tree.arc", name: "Arc Diagram", fn: tree.renderArc },
  78: { renderer: "tree.adjacency_matrix", name: "Adjacency Matrix", fn: tree.renderAdjacencyMatrix },
  79: { renderer: "geo.choropleth", name: "Choropleth Map", fn: geo.renderChoropleth },
  80: { renderer: "geo.proportional_symbol", name: "Proportional Symbol Map", fn: geo.renderProportionalSymbol },
  81: { renderer: "geo.point_map", name: "Point / Pin Map", fn: geo.renderPointMap },
  82: { renderer: "geo.heat_map", name: "Heat / Density Map", fn: geo.renderHeatMap },
  83: { renderer: "geo.flow_map", name: "Flow / Origin-Destination Map", fn: geo.renderFlowMap },
  84: { renderer: "geo.hexbin_map", name: "Hexbin / Grid Map", fn: geo.renderHexbinMap },
  85: { renderer: "geo.cartogram", name: "Cartogram", fn: geo.renderCartogram },
  86: { renderer: "geo.isopleth", name: "Isopleth / Contour Map", fn: geo.renderIsopleth },
  87: { renderer: "text.gantt", name: "Gantt Chart", fn: text.renderGantt },
  88: { renderer: "text.milestone_timeline", name: "Milestone Timeline", fn: text.renderMilestoneTimeline },
  89: { renderer: "text.roadmap", name: "Swimlane Roadmap", fn: text.renderRoadmap },
  90: { renderer: "text.word_cloud", name: "Word Cloud", fn: text.renderWordCloud },
  91: { renderer: "text.phrase_net", name: "Phrase Net / Co-Occurrence Graph", fn: text.renderPhraseNet },
  92: { renderer: "text.doc_heatmap", name: "Document Heat / Citation Map", fn: text.renderDocHeatmap },
  93: { renderer: "text.kwic", name: "Concordance / KWIC Strip", fn: text.renderKWIC },
  94: { renderer: "text.er_diagram", name: "Entity-Relationship (ER) Diagram", fn: text.renderERDiagram },
  95: { renderer: "kpi.scorecard", name: "KPI Scorecard / Stat Card", fn: kpi.renderScorecard },
  96: { renderer: "kpi.gauge", name: "Gauge / Dial Chart", fn: kpi.renderGauge },
  97: { renderer: "kpi.progress", name: "Progress Bar / Ring", fn: kpi.renderProgress },
  98: { renderer: "kpi.spc", name: "Control Chart (SPC)", fn: kpi.renderSPC },
  99: { renderer: "kpi.pareto", name: "Pareto Chart", fn: kpi.renderPareto },
  100: { renderer: "kpi.quadrant", name: "Quadrant / 2×2 Matrix", fn: kpi.renderQuadrant },
};

export function renderView(input: RenderInput): RenderOutput {
  const entry = RENDERER_MAP[input.viewId];
  if (!entry) {
    throw new Error(`Unknown view ID: ${input.viewId}`);
  }
  if (!input.rows || input.rows.length === 0) {
    throw new Error(`Cannot render view ${input.viewId} (${entry.name}) with empty rows`);
  }
  const el = entry.fn(input);
  const marks = el.querySelectorAll("[data-mark-id]").length || (el.hasAttribute("data-mark-id") ? 1 : 0);
  const kind: "svg" | "html" = el.tagName.toLowerCase() === "svg" || el.querySelector("svg") ? "svg" : "html";
  const companionTable = buildCompanionTable(input.rows, input.title ?? entry.name);
  return {
    viewId: input.viewId,
    renderer: entry.renderer,
    container: el,
    kind,
    markCount: marks,
    accessibleSummary: `${entry.name} displaying ${input.rows.length} verified record(s).`,
    companionTable,
  };
}
