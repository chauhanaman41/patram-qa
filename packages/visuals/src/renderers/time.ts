import { attachMarkAttrs, colorAt, createSvg, linearScale, numericVals, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderLineChart(input: RenderInput): Element {
  const svg = createSvg(640, 320, input.title ?? "Line Chart");
  const vals = numericVals(input.rows);
  const sx = linearScale(0, Math.max(1, input.rows.length - 1), 65, 600);
  const sy = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 270, 35);
  const pts = input.rows.map((r, i) => `${sx(i)},${sy(Number(r.value ?? 0))}`).join(" ");
  svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: colorAt(0), "stroke-width": 2.5 }));
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const dot = svgEl("circle", { cx: sx(i), cy: sy(v), r: 5, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? r.label ?? i), v);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderMultiLine(input: RenderInput): Element {
  const svg = createSvg(640, 320, input.title ?? "Multi-Line Chart");
  const bySer = new Map<string, number[]>();
  input.rows.forEach((r) => {
    const s = String(r.series ?? r.entity ?? "S1");
    bySer.set(s, [...(bySer.get(s) ?? []), Number(r.value ?? 0)]);
  });
  const all = [...bySer.values()].flat();
  const sy = linearScale(Math.min(...all, 0), Math.max(...all, 1), 270, 35);
  let si = 0;
  for (const [ser, arr] of bySer.entries()) {
    const sx = linearScale(0, Math.max(1, arr.length - 1), 65, 580);
    const pts = arr.map((v, i) => `${sx(i)},${sy(v)}`).join(" ");
    const pl = svgEl("polyline", { points: pts, fill: "none", stroke: colorAt(si), "stroke-width": 2.5 });
    attachMarkAttrs(pl, `m-ser-${si}`, ser, ser, arr[arr.length - 1]);
    svg.appendChild(pl);
    svg.appendChild(svgEl("text", { x: 586, y: sy(arr[arr.length - 1]) + 4, "font-size": 11, fill: colorAt(si) }, ser));
    si += 1;
  }
  return svg;
}

export function renderStepLine(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Step Line Chart");
  const vals = numericVals(input.rows);
  const sx = linearScale(0, Math.max(1, input.rows.length - 1), 65, 595);
  const sy = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 255, 35);
  let d = "";
  input.rows.forEach((r, i) => {
    const x = sx(i);
    const y = sy(Number(r.value ?? 0));
    d += i === 0 ? `M ${x} ${y}` : ` H ${x} V ${y}`;
    const dot = svgEl("circle", { cx: x, cy: y, r: 4, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), r.value);
    svg.appendChild(dot);
  });
  svg.appendChild(svgEl("path", { d, fill: "none", stroke: colorAt(0), "stroke-width": 2.5 }));
  return svg;
}

export function renderArea(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Area Chart");
  const vals = numericVals(input.rows);
  const sx = linearScale(0, Math.max(1, input.rows.length - 1), 65, 595);
  const sy = linearScale(0, Math.max(...vals, 1), 255, 35);
  const poly = [`65,${sy(0)}`, ...input.rows.map((r, i) => `${sx(i)},${sy(Number(r.value ?? 0))}`), `${sx(Math.max(0, input.rows.length - 1))},${sy(0)}`].join(" ");
  const area = svgEl("polygon", { points: poly, fill: "rgba(0,114,178,0.28)", stroke: colorAt(0), "stroke-width": 2 });
  attachMarkAttrs(area, "m1", "area", "Volume area", vals[vals.length - 1] ?? 0);
  svg.appendChild(area);
  return svg;
}

export function renderStackedArea(input: RenderInput): Element {
  return renderArea({ ...input, title: input.title ?? "Stacked Area Chart" });
}

export function renderStreamgraph(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Streamgraph");
  const vals = numericVals(input.rows);
  const maxTot = Math.max(1, ...vals);
  const sx = linearScale(0, Math.max(1, input.rows.length - 1), 60, 600);
  const sy = linearScale(-maxTot / 2, maxTot / 2, 260, 40);
  const upper = input.rows.map((r, i) => `${sx(i)},${sy(Number(r.value ?? 0) / 2)}`);
  const lower = [...input.rows].reverse().map((r, i) => `${sx(input.rows.length - 1 - i)},${sy(-Number(r.value ?? 0) / 2)}`);
  const ribbon = svgEl("polygon", { points: [...upper, ...lower].join(" "), fill: colorAt(2), opacity: 0.78 });
  attachMarkAttrs(ribbon, "m1", "stream", "Centered stream", maxTot);
  svg.appendChild(ribbon);
  return svg;
}

export function renderCandlestick(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Candlestick Chart");
  const lows = input.rows.map((r) => Number(r.low ?? r.value ?? 0));
  const highs = input.rows.map((r) => Number(r.high ?? r.value ?? 1));
  const sy = linearScale(Math.min(...lows), Math.max(...highs, Math.min(...lows) + 1), 260, 35);
  input.rows.forEach((r, i) => {
    const o = Number(r.open ?? r.value ?? 0);
    const hi = Number(r.high ?? Math.max(o, 1));
    const lo = Number(r.low ?? Math.min(o, 0));
    const c = Number(r.close ?? o);
    const cx = 120 + i * 110;
    svg.appendChild(svgEl("line", { x1: cx, y1: sy(hi), x2: cx, y2: sy(lo), stroke: "#111827", "stroke-width": 2 }));
    const bodyY = Math.min(sy(o), sy(c));
    const bodyH = Math.max(2, Math.abs(sy(o) - sy(c)));
    const rect = svgEl("rect", { x: cx - 18, y: bodyY, width: 36, height: bodyH, fill: c >= o ? "#009E73" : "#D55E00" });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), `O=${o} H=${hi} L=${lo} C=${c}`);
    svg.appendChild(rect);
  });
  return svg;
}

export function renderOHLC(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "OHLC Bar Chart");
  const lows = input.rows.map((r) => Number(r.low ?? r.value ?? 0));
  const highs = input.rows.map((r) => Number(r.high ?? r.value ?? 1));
  const sy = linearScale(Math.min(...lows), Math.max(...highs, Math.min(...lows) + 1), 260, 35);
  input.rows.forEach((r, i) => {
    const o = Number(r.open ?? r.value ?? 0);
    const hi = Number(r.high ?? Math.max(o, 1));
    const lo = Number(r.low ?? Math.min(o, 0));
    const c = Number(r.close ?? o);
    const cx = 120 + i * 110;
    const g = svgEl("g", {});
    g.appendChild(svgEl("line", { x1: cx, y1: sy(hi), x2: cx, y2: sy(lo), stroke: "#111827", "stroke-width": 2.5 }));
    g.appendChild(svgEl("line", { x1: cx - 14, y1: sy(o), x2: cx, y2: sy(o), stroke: colorAt(0), "stroke-width": 2.5 }));
    g.appendChild(svgEl("line", { x1: cx, y1: sy(c), x2: cx + 14, y2: sy(c), stroke: colorAt(1), "stroke-width": 2.5 }));
    attachMarkAttrs(g, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), `O=${o} H=${hi} L=${lo} C=${c}`);
    svg.appendChild(g);
  });
  return svg;
}

export function renderHorizon(input: RenderInput): Element {
  const svg = createSvg(640, 140, input.title ?? "Horizon Chart");
  const bw = Number(input.parameters?.band_width ?? 10);
  const segW = 540 / Math.max(1, input.rows.length);
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const bands = Math.min(4, Math.ceil(Math.abs(v) / Math.max(1, bw)));
    const rect = svgEl("rect", { x: 50 + i * segW, y: 25, width: Math.max(4, segW - 2), height: 80, fill: v < 0 ? "#D55E00" : "#0072B2", opacity: Math.min(1, 0.25 * bands) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), v);
    svg.appendChild(rect);
  });
  return svg;
}

export function renderCalendarHeatmap(input: RenderInput): Element {
  const svg = createSvg(640, 180, input.title ?? "Calendar Heatmap");
  const maxV = Math.max(1, ...numericVals(input.rows));
  for (let i = 0; i < Math.max(28, input.rows.length); i += 1) {
    const r = input.rows[i];
    const col = Math.floor(i / 7);
    const row = i % 7;
    const v = r ? Number(r.value ?? 0) : null;
    const cell = svgEl("rect", { x: 40 + col * 24, y: 20 + row * 20, width: 18, height: 16, fill: v === null ? "#f3f4f6" : `rgba(0,114,178,${0.15 + 0.8 * (v / maxV)})`, stroke: "#e5e7eb" });
    if (r) attachMarkAttrs(cell, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), v);
    svg.appendChild(cell);
  }
  return svg;
}
