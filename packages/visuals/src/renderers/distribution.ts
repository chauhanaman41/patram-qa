import { seededHash } from "../layout.js";
import { attachMarkAttrs, colorAt, createSvg, linearScale, numericVals, quantileType7, sampleStd, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderHistogram(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Histogram");
  const vals = numericVals(input.rows).sort((a, b) => a - b);
  if (vals.length === 0) return svg;
  const lo = vals[0];
  const hi = vals[vals.length - 1];
  const iqr = quantileType7(vals, 0.75) - quantileType7(vals, 0.25);
  const bw = lo === hi ? 1 : iqr > 0 ? (2 * iqr) / vals.length ** (1 / 3) : (hi - lo) / Math.max(1, Math.ceil(Math.sqrt(vals.length)));
  const k = lo === hi ? 1 : Math.max(1, Math.ceil((hi - lo) / bw));
  const counts = new Array<number>(k).fill(0);
  vals.forEach((v) => {
    const idx = lo === hi ? 0 : v >= hi ? k - 1 : Math.min(k - 1, Math.max(0, Math.floor((v - lo) / bw)));
    counts[idx] += 1;
  });
  const sy = linearScale(0, Math.max(1, ...counts), 260, 35);
  const barW = 540 / k;
  counts.forEach((c, i) => {
    const rect = svgEl("rect", { x: 55 + i * barW, y: sy(c), width: Math.max(2, barW - 2), height: sy(0) - sy(c), fill: colorAt(0) });
    attachMarkAttrs(rect, `m-bin-${i}`, `bin-${i}`, `Bin ${i + 1}`, c);
    svg.appendChild(rect);
  });
  return svg;
}

export function renderBoxplot(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Box-and-Whisker Plot");
  const vals = numericVals(input.rows).sort((a, b) => a - b);
  if (!vals.length) return svg;
  const q1 = quantileType7(vals, 0.25);
  const med = quantileType7(vals, 0.5);
  const q3 = quantileType7(vals, 0.75);
  const iqr = q3 - q1;
  const loF = q1 - 1.5 * iqr;
  const hiF = q3 + 1.5 * iqr;
  const inside = vals.filter((v) => v >= loF && v <= hiF);
  const outliers = vals.filter((v) => v < loF || v > hiF);
  const sx = linearScale(vals[0], vals[vals.length - 1] || vals[0] + 1, 70, 580);
  svg.appendChild(svgEl("line", { x1: sx(inside[0] ?? vals[0]), y1: 130, x2: sx(inside[inside.length - 1] ?? vals[vals.length - 1]), y2: 130, stroke: "#374151", "stroke-width": 2 }));
  const box = svgEl("rect", { x: sx(q1), y: 95, width: Math.max(2, sx(q3) - sx(q1)), height: 70, fill: "rgba(0,114,178,0.28)", stroke: colorAt(0), "stroke-width": 2 });
  attachMarkAttrs(box, "m-box", "iqr", "IQR", `${q1}–${q3}`);
  svg.appendChild(box);
  svg.appendChild(svgEl("line", { x1: sx(med), y1: 95, x2: sx(med), y2: 165, stroke: colorAt(1), "stroke-width": 3 }));
  outliers.forEach((o, i) => {
    const dot = svgEl("circle", { cx: sx(o), cy: 130, r: 5, fill: "#D55E00" });
    attachMarkAttrs(dot, `m-out-${i}`, `out-${i}`, "Outlier", o);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderKDE(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Gaussian KDE Plot");
  const vals = numericVals(input.rows);
  if (vals.length < 2) return svg;
  const sd = sampleStd(vals) || 1;
  const bw = 1.06 * sd * vals.length ** -0.2;
  const lo = Math.min(...vals) - 4 * bw;
  const hi = Math.max(...vals) + 4 * bw;
  const pts: { x: number; y: number }[] = [];
  for (let i = 0; i < 60; i += 1) {
    const x = lo + (i / 59) * (hi - lo);
    const y = vals.reduce((s, v) => s + Math.exp(-0.5 * ((x - v) / bw) ** 2), 0) / (vals.length * bw * Math.sqrt(2 * Math.PI));
    pts.push({ x, y });
  }
  const sx = linearScale(lo, hi, 55, 595);
  const sy = linearScale(0, Math.max(...pts.map((p) => p.y), 0.001), 245, 35);
  const curve = svgEl("polyline", { points: pts.map((p) => `${sx(p.x)},${sy(p.y)}`).join(" "), fill: "none", stroke: colorAt(0), "stroke-width": 2.5 });
  attachMarkAttrs(curve, "m-kde", "kde", "Density", bw.toFixed(3));
  svg.appendChild(curve);
  return svg;
}

export function renderViolin(input: RenderInput): Element {
  const svg = createSvg(400, 300, input.title ?? "Violin Plot");
  const vals = numericVals(input.rows);
  const lo = Math.min(...vals, 0);
  const hi = Math.max(...vals, 1);
  const sy = linearScale(lo, hi, 260, 40);
  const sd = sampleStd(vals) || 1;
  const bw = 1.06 * sd * Math.max(1, vals.length) ** -0.2;
  const left: string[] = [];
  const right: string[] = [];
  for (let i = 0; i < 30; i += 1) {
    const v = lo + (i / 29) * (hi - lo);
    const d = vals.reduce((s, x) => s + Math.exp(-0.5 * ((v - x) / bw) ** 2), 0) / Math.max(1, vals.length);
    const off = d * 110;
    left.push(`${200 - off},${sy(v)}`);
    right.unshift(`${200 + off},${sy(v)}`);
  }
  const poly = svgEl("polygon", { points: [...left, ...right].join(" "), fill: "rgba(0,114,178,0.3)", stroke: colorAt(0), "stroke-width": 2 });
  attachMarkAttrs(poly, "m-violin", "violin", "Mirrored Violin KDE", vals.length);
  svg.appendChild(poly);
  return svg;
}

export function renderBeeswarm(input: RenderInput): Element {
  const svg = createSvg(640, 240, input.title ?? "Beeswarm Plot");
  const vals = numericVals(input.rows);
  const sx = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 60, 590);
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const offset = ((i % 2 === 0 ? 1 : -1) * Math.floor((i + 1) / 2)) * 10;
    const dot = svgEl("circle", { cx: sx(v), cy: 120 + (offset % 60), r: 5, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), v);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderStrip(input: RenderInput): Element {
  const svg = createSvg(640, 220, input.title ?? "Strip Plot (Jittered)");
  const vals = numericVals(input.rows);
  const sx = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 60, 590);
  input.rows.forEach((r, i) => {
    const rid = String(r.row_id ?? `r${i + 1}`);
    const v = Number(r.value ?? 0);
    const jitter = (seededHash(rid) - 0.5) * 60;
    const dot = svgEl("circle", { cx: sx(v), cy: 110 + jitter, r: 5, fill: colorAt(2), opacity: 0.85 });
    attachMarkAttrs(dot, `m${i + 1}`, rid, String(r.label ?? i), v);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderCDF(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Empirical CDF");
  const vals = numericVals(input.rows).sort((a, b) => a - b);
  if (!vals.length) return svg;
  const sx = linearScale(vals[0], vals[vals.length - 1] || vals[0] + 1, 65, 595);
  const sy = linearScale(0, 1, 260, 35);
  let d = `M ${sx(vals[0])} ${sy(0)}`;
  vals.forEach((v, i) => {
    const f = (i + 1) / vals.length;
    d += ` H ${sx(v)} V ${sy(f)}`;
  });
  const path = svgEl("path", { d, fill: "none", stroke: colorAt(0), "stroke-width": 2.5 });
  attachMarkAttrs(path, "m-cdf", "cdf", "CDF", 1);
  svg.appendChild(path);
  return svg;
}

export function renderQQ(input: RenderInput): Element {
  const svg = createSvg(400, 340, input.title ?? "Normal Q-Q Plot");
  const vals = numericVals(input.rows).sort((a, b) => a - b);
  const sy = linearScale(vals[0] ?? 0, vals[vals.length - 1] ?? 1, 290, 40);
  const sx = linearScale(-2.5, 2.5, 50, 360);
  svg.appendChild(svgEl("line", { x1: 50, y1: 290, x2: 360, y2: 40, stroke: "#9ca3af", "stroke-dasharray": "4,4" }));
  vals.forEach((v, i) => {
    const p = (i + 0.5) / vals.length;
    const approxZ = (p - 0.5) * 4.5;
    const dot = svgEl("circle", { cx: sx(approxZ), cy: sy(v), r: 4.5, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, `qq-${i}`, `Quantile ${i + 1}`, v);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderErrorBar(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Error Bar Chart");
  const all = input.rows.flatMap((r) => [Number(r.low ?? r.value ?? 0), Number(r.high ?? r.value ?? 1)]);
  const sy = linearScale(Math.min(...all), Math.max(...all, 1), 240, 40);
  input.rows.forEach((r, i) => {
    const x = 140 + i * 160;
    const v = Number(r.value ?? 0);
    const lo = Number(r.low ?? v);
    const hi = Number(r.high ?? v);
    svg.appendChild(svgEl("line", { x1: x, y1: sy(lo), x2: x, y2: sy(hi), stroke: "#374151", "stroke-width": 2 }));
    svg.appendChild(svgEl("line", { x1: x - 12, y1: sy(lo), x2: x + 12, y2: sy(lo), stroke: "#374151", "stroke-width": 2 }));
    svg.appendChild(svgEl("line", { x1: x - 12, y1: sy(hi), x2: x + 12, y2: sy(hi), stroke: "#374151", "stroke-width": 2 }));
    const dot = svgEl("circle", { cx: x, cy: sy(v), r: 6, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), `${v} [${lo}, ${hi}]`);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderRidgeline(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Ridgeline Plot");
  const groups = [...new Set(input.rows.map((r) => String(r.group ?? "G1")))];
  groups.forEach((g, gi) => {
    const sub = input.rows.filter((r) => String(r.group ?? "G1") === g);
    const baseY = 90 + gi * 75;
    const sx = linearScale(0, Math.max(1, sub.length - 1), 65, 595);
    const maxV = Math.max(1, ...numericVals(sub));
    const pts = [`65,${baseY}`, ...sub.map((r, i) => `${sx(i)},${baseY - (Number(r.value ?? 0) / maxV) * 55}`), `595,${baseY}`].join(" ");
    const poly = svgEl("polygon", { points: pts, fill: colorAt(gi), opacity: 0.65, stroke: "#fff" });
    attachMarkAttrs(poly, `m-ridge-${gi}`, g, g, sub.length);
    svg.appendChild(poly);
  });
  return svg;
}
