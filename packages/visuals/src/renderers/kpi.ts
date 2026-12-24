import { attachMarkAttrs, colorAt, createSvg, linearScale, numericVals, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderScorecard(input: RenderInput): Element {
  const card = document.createElement("div");
  card.className = "v-095-kpi-scorecard";
  card.style.padding = "20px";
  card.style.border = "1px solid #cbd5e1";
  card.style.borderRadius = "8px";
  const r = input.rows[0] ?? {};
  const val = r.value ?? "—";
  const label = document.createElement("div");
  label.textContent = String(input.title ?? r.label ?? "Metric");
  label.style.fontSize = "14px";
  label.style.color = "#475569";
  const num = document.createElement("div");
  num.textContent = `${val}${input.unit ? ` ${input.unit}` : ""}`;
  num.style.fontSize = "36px";
  num.style.fontWeight = "700";
  num.style.fontVariantNumeric = "tabular-nums";
  attachMarkAttrs(card, "m1", String(r.row_id ?? "r1"), label.textContent, val);
  card.append(label, num);
  return card;
}

export function renderGauge(input: RenderInput): Element {
  const svg = createSvg(360, 220, input.title ?? "Gauge / Dial Chart");
  const actual = Number(input.rows[0]?.value ?? 75);
  const min = Number(input.parameters?.min ?? 0);
  const max = Number(input.parameters?.max ?? 100);
  const pct = max > min ? Math.max(0, Math.min(1, (actual - min) / (max - min))) : 0;
  svg.appendChild(svgEl("path", { d: "M 60 180 A 120 120 0 0 1 300 180", fill: "none", stroke: "#e5e7eb", "stroke-width": 20 }));
  const ang = Math.PI - pct * Math.PI;
  const nx = 180 + 100 * Math.cos(ang);
  const ny = 180 - 100 * Math.sin(ang);
  const needle = svgEl("line", { x1: 180, y1: 180, x2: nx, y2: ny, stroke: colorAt(1), "stroke-width": 4 });
  attachMarkAttrs(needle, "m1", "gauge", "Actual", actual);
  svg.appendChild(needle);
  svg.appendChild(svgEl("text", { x: 180, y: 205, "text-anchor": "middle", "font-size": 16, "font-weight": 700 }, `${actual} (${min}–${max})`));
  return svg;
}

export function renderProgress(input: RenderInput): Element {
  const wrap = document.createElement("div");
  wrap.className = "v-097-progress";
  const actual = Number(input.rows[0]?.value ?? 120);
  const target = Number(input.parameters?.target ?? input.rows[0]?.target ?? 100);
  const pct = target > 0 ? (actual / target) * 100 : 0;
  const overflow = pct > 100;
  const svg = createSvg(520, 72, input.title ?? "Progress Bar");
  svg.appendChild(svgEl("rect", { x: 20, y: 26, width: 400, height: 22, rx: 11, fill: "#e5e7eb" }));
  const bar = svgEl("rect", { x: 20, y: 26, width: Math.min(400, (pct / 100) * 400), height: 22, rx: 11, fill: overflow ? "#D55E00" : "#0072B2" });
  attachMarkAttrs(bar, "m1", "progress", "Completion", `${pct.toFixed(1)}%`);
  svg.appendChild(bar);
  svg.appendChild(svgEl("text", { x: 432, y: 42, "font-size": 13, "font-weight": 700 }, `${actual}/${target} (${pct.toFixed(0)}%)`));
  wrap.appendChild(svg);
  if (overflow) {
    const badge = document.createElement("span");
    badge.textContent = `Overflow: ${pct.toFixed(0)}%`;
    badge.style.color = "#D55E00";
    badge.style.fontWeight = "700";
    wrap.appendChild(badge);
  }
  return wrap;
}

export function renderSPC(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "SPC Control Chart");
  const vals = numericVals(input.rows);
  if (vals.length < 2) return svg;
  const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
  const mrs = vals.slice(1).map((v, i) => Math.abs(v - vals[i]));
  const mrBar = mrs.reduce((a, b) => a + b, 0) / mrs.length;
  const ucl = mean + 3 * (mrBar / 1.128);
  const lcl = mean - 3 * (mrBar / 1.128);
  const sx = linearScale(0, vals.length - 1, 60, 600);
  const sy = linearScale(Math.min(lcl, ...vals), Math.max(ucl, ...vals), 260, 35);
  svg.appendChild(svgEl("line", { x1: 60, y1: sy(ucl), x2: 600, y2: sy(ucl), stroke: "#D55E00", "stroke-dasharray": "4,4" }));
  svg.appendChild(svgEl("line", { x1: 60, y1: sy(mean), x2: 600, y2: sy(mean), stroke: "#009E73" }));
  svg.appendChild(svgEl("line", { x1: 60, y1: sy(lcl), x2: 600, y2: sy(lcl), stroke: "#D55E00", "stroke-dasharray": "4,4" }));
  svg.appendChild(svgEl("polyline", { points: vals.map((v, i) => `${sx(i)},${sy(v)}`).join(" "), fill: "none", stroke: colorAt(0), "stroke-width": 2 }));
  vals.forEach((v, i) => {
    const dot = svgEl("circle", { cx: sx(i), cy: sy(v), r: 4, fill: v > ucl || v < lcl ? "#D55E00" : colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, `p${i}`, `Obs ${i + 1}`, v);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderPareto(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Pareto Chart");
  const sorted = [...input.rows].sort((a, b) => Number(b.value ?? 0) - Number(a.value ?? 0));
  const total = sorted.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0) || 1;
  const maxV = Math.max(1, ...sorted.map((r) => Number(r.value ?? 0)));
  const syBar = linearScale(0, maxV, 255, 35);
  const syPct = linearScale(0, 100, 255, 35);
  const bw = 500 / Math.max(1, sorted.length);
  let cum = 0;
  const linePts: string[] = [];
  sorted.forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    cum += v;
    const pct = (cum / total) * 100;
    const x = 65 + i * bw;
    const rect = svgEl("rect", { x: x + 6, y: syBar(v), width: bw - 12, height: syBar(0) - syBar(v), fill: colorAt(0) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label), `${v} (${pct.toFixed(1)}%)`);
    svg.appendChild(rect);
    linePts.push(`${x + bw / 2},${syPct(pct)}`);
    svg.appendChild(svgEl("text", { x: x + bw / 2, y: 276, "text-anchor": "middle", "font-size": 11 }, String(r.label)));
  });
  svg.appendChild(svgEl("polyline", { points: linePts.join(" "), fill: "none", stroke: colorAt(1), "stroke-width": 2.5 }));
  svg.appendChild(svgEl("line", { x1: 65, y1: syPct(80), x2: 565, y2: syPct(80), stroke: "#9ca3af", "stroke-dasharray": "4,4" }));
  return svg;
}

export function renderQuadrant(input: RenderInput): Element {
  const svg = createSvg(480, 360, input.title ?? "Quadrant / 2×2 Matrix");
  const xc = Number(input.parameters?.x_cutoff ?? 50);
  const yc = Number(input.parameters?.y_cutoff ?? 50);
  const sx = linearScale(0, 100, 50, 440);
  const sy = linearScale(0, 100, 315, 35);
  svg.appendChild(svgEl("rect", { x: 50, y: 35, width: 390, height: 280, fill: "#f8fafc", stroke: "#cbd5e1" }));
  svg.appendChild(svgEl("line", { x1: sx(xc), y1: 35, x2: sx(xc), y2: 315, stroke: "#334155", "stroke-dasharray": "4,4" }));
  svg.appendChild(svgEl("line", { x1: 50, y1: sy(yc), x2: 440, y2: sy(yc), stroke: "#334155", "stroke-dasharray": "4,4" }));
  input.rows.forEach((r, i) => {
    const x = Number(r.x ?? r.value ?? 50);
    const y = Number(r.y ?? r.value ?? 50);
    const quad = `${x >= xc ? "high" : "low"}_${y >= yc ? "high" : "low"}`;
    const dot = svgEl("circle", { cx: sx(x), cy: sy(y), r: 8, fill: colorAt(quad === "high_high" ? 2 : 0) });
    dot.setAttribute("data-quadrant", quad);
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.entity ?? r.label), `${x},${y} (${quad})`);
    svg.appendChild(dot);
  });
  return svg;
}
