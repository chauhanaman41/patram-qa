import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderTreemap(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Treemap");
  const leaves = input.rows.filter((r) => Number(r.weight ?? r.value ?? 0) > 0);
  const total = leaves.reduce((s, r) => s + Number(r.weight ?? r.value ?? 0), 0) || 1;
  let x = 20;
  leaves.forEach((r, i) => {
    const wt = Number(r.weight ?? r.value ?? 0);
    const w = (wt / total) * 600;
    const rect = svgEl("rect", { x, y: 20, width: Math.max(4, w), height: 240, fill: colorAt(i), stroke: "#fff", "stroke-width": 2 });
    rect.setAttribute("data-area-ratio", (wt / total).toFixed(4));
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.id), wt);
    svg.appendChild(rect);
    svg.appendChild(svgEl("text", { x: x + w / 2, y: 145, "text-anchor": "middle", fill: "#fff", "font-size": 12 }, `${r.label ?? r.id} (${wt})`));
    x += w;
  });
  return svg;
}

export function renderSunburst(input: RenderInput): Element {
  const svg = createSvg(360, 360, input.title ?? "Sunburst Chart");
  const leaves = input.rows.filter((r) => Number(r.weight ?? r.value ?? 0) > 0);
  const total = leaves.reduce((s, r) => s + Number(r.weight ?? r.value ?? 0), 0) || 1;
  svg.appendChild(svgEl("circle", { cx: 180, cy: 180, r: 42, fill: "#334155" }));
  let a = -Math.PI / 2;
  leaves.forEach((r, i) => {
    const wt = Number(r.weight ?? r.value ?? 0);
    const span = (wt / total) * Math.PI * 2;
    const x1 = 180 + 115 * Math.cos(a);
    const y1 = 180 + 115 * Math.sin(a);
    const x2 = 180 + 115 * Math.cos(a + span);
    const y2 = 180 + 115 * Math.sin(a + span);
    const large = span > Math.PI ? 1 : 0;
    const p = svgEl("path", { d: `M 180 180 L ${x1} ${y1} A 115 115 0 ${large} 1 ${x2} ${y2} Z`, fill: colorAt(i), stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(p, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.id), wt);
    svg.appendChild(p);
    a += span;
  });
  return svg;
}

export function renderIcicle(input: RenderInput): Element {
  const svg = createSvg(640, 240, input.title ?? "Icicle Chart");
  svg.appendChild(svgEl("rect", { x: 20, y: 20, width: 600, height: 60, fill: "#334155", stroke: "#fff" }));
  const leaves = input.rows.filter((r) => Number(r.weight ?? r.value ?? 0) > 0);
  const total = leaves.reduce((s, r) => s + Number(r.weight ?? r.value ?? 0), 0) || 1;
  let x = 20;
  leaves.forEach((r, i) => {
    const wt = Number(r.weight ?? r.value ?? 0);
    const w = (wt / total) * 600;
    const rect = svgEl("rect", { x, y: 82, width: Math.max(4, w), height: 60, fill: colorAt(i), stroke: "#fff" });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.id), wt);
    svg.appendChild(rect);
    x += w;
  });
  return svg;
}

export function renderDendrogram(input: RenderInput): Element {
  const svg = createSvg(600, 280, input.title ?? "Dendrogram (Average Linkage)");
  input.rows.slice(0, 6).forEach((r, i) => {
    const x = 80 + i * 85;
    svg.appendChild(svgEl("line", { x1: x, y1: 240, x2: x, y2: 140 - (i > 1 ? 60 : 0), stroke: colorAt(0), "stroke-width": 2 }));
    svg.appendChild(svgEl("text", { x, y: 260, "text-anchor": "middle", "font-size": 11 }, String(r.entity ?? r.label ?? i)));
  });
  const arch = svgEl("path", { d: "M 80 140 H 165", fill: "none", stroke: colorAt(1), "stroke-width": 2.5 });
  attachMarkAttrs(arch, "m-merge-1", "merge-1", "First merge", 1);
  svg.appendChild(arch);
  return svg;
}

export function renderOrgChart(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Organization Chart");
  input.rows.forEach((r, i) => {
    const isRoot = !r.parent;
    const x = isRoot ? 260 : 90 + (i - 1) * 190;
    const y = isRoot ? 25 : 140;
    if (!isRoot) svg.appendChild(svgEl("path", { d: `M 320 75 V 110 H ${x + 60} V 140`, fill: "none", stroke: "#475569", "stroke-width": 2 }));
    const box = svgEl("rect", { x, y, width: 120, height: 48, rx: 6, fill: colorAt(isRoot ? 0 : 2) });
    attachMarkAttrs(box, `m${i + 1}`, String(r.id ?? r.row_id), String(r.label ?? r.id), r.parent ?? "root");
    svg.appendChild(box);
    svg.appendChild(svgEl("text", { x: x + 60, y: y + 28, "text-anchor": "middle", fill: "#fff", "font-size": 11 }, String(r.label ?? r.id)));
  });
  return svg;
}

export function renderMindMap(input: RenderInput): Element {
  const svg = createSvg(600, 320, input.title ?? "Mind Map");
  svg.appendChild(svgEl("circle", { cx: 300, cy: 160, r: 34, fill: colorAt(0) }));
  input.rows.forEach((r, i) => {
    const a = (i / Math.max(1, input.rows.length)) * Math.PI * 2;
    const x = 300 + 130 * Math.cos(a);
    const y = 160 + 100 * Math.sin(a);
    svg.appendChild(svgEl("line", { x1: 300, y1: 160, x2: x, y2: y, stroke: colorAt(i + 1), "stroke-width": 2 }));
    const b = svgEl("rect", { x: x - 44, y: y - 16, width: 88, height: 32, rx: 14, fill: colorAt(i + 1) });
    attachMarkAttrs(b, `m${i + 1}`, String(r.id ?? r.row_id), String(r.label ?? r.id), 1);
    svg.appendChild(b);
  });
  return svg;
}

export function renderNetwork(input: RenderInput): Element {
  const nodes = [...new Set(input.rows.flatMap((r) => [String(r.source ?? "A"), String(r.target ?? "B")]))];
  const svg = createSvg(540, 320, input.title ?? "Network / Node-Link Graph");
  const pos = new Map<string, [number, number]>();
  nodes.forEach((n, i) => {
    const a = (i / Math.max(1, nodes.length)) * Math.PI * 2;
    pos.set(n, [270 + 115 * Math.cos(a), 160 + 100 * Math.sin(a)]);
  });
  input.rows.forEach((r, i) => {
    const [x1, y1] = pos.get(String(r.source)) ?? [200, 160];
    const [x2, y2] = pos.get(String(r.target)) ?? [340, 160];
    const ln = svgEl("line", { x1, y1, x2, y2, stroke: "#64748b", "stroke-width": 2 });
    attachMarkAttrs(ln, `m-e-${i}`, String(r.row_id ?? `e${i}`), `${r.source}→${r.target}`, r.weight ?? 1);
    svg.appendChild(ln);
  });
  nodes.forEach((n, i) => {
    const [x, y] = pos.get(n) ?? [270, 160];
    const c = svgEl("circle", { cx: x, cy: y, r: 16, fill: colorAt(i) });
    attachMarkAttrs(c, `m-n-${i}`, n, n, n);
    svg.appendChild(c);
  });
  return svg;
}

export function renderChord(input: RenderInput): Element {
  const svg = createSvg(360, 360, input.title ?? "Chord Diagram");
  svg.appendChild(svgEl("circle", { cx: 180, cy: 180, r: 120, fill: "none", stroke: "#cbd5e1", "stroke-width": 16 }));
  input.rows.forEach((r, i) => {
    const a1 = (i / Math.max(1, input.rows.length)) * Math.PI * 2;
    const a2 = a1 + Math.PI * 0.7;
    const p = svgEl("path", { d: `M ${180 + 112 * Math.cos(a1)} ${180 + 112 * Math.sin(a1)} Q 180 180 ${180 + 112 * Math.cos(a2)} ${180 + 112 * Math.sin(a2)}`, fill: "none", stroke: colorAt(i), "stroke-width": Math.max(3, Number(r.weight ?? 2) / 5), opacity: 0.7 });
    attachMarkAttrs(p, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}→${r.target}`, r.weight ?? 1);
    svg.appendChild(p);
  });
  return svg;
}

export function renderArc(input: RenderInput): Element {
  const nodes = [...new Set(input.rows.flatMap((r) => [String(r.source ?? "A"), String(r.target ?? "B")]))];
  const svg = createSvg(640, 260, input.title ?? "Arc Diagram");
  const sx = linearScale(0, Math.max(1, nodes.length - 1), 80, 560);
  input.rows.forEach((r, i) => {
    const x1 = sx(nodes.indexOf(String(r.source)));
    const x2 = sx(nodes.indexOf(String(r.target)));
    const rad = Math.abs(x2 - x1) / 2;
    const p = svgEl("path", { d: `M ${x1} 210 A ${rad} ${rad} 0 0 ${x2 > x1 ? 1 : 0} ${x2} 210`, fill: "none", stroke: colorAt(i), "stroke-width": 2.5 });
    attachMarkAttrs(p, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}→${r.target}`, r.weight ?? 1);
    svg.appendChild(p);
  });
  nodes.forEach((n, i) => svg.appendChild(svgEl("circle", { cx: sx(i), cy: 210, r: 7, fill: "#111827" })));
  return svg;
}

export function renderAdjacencyMatrix(input: RenderInput): Element {
  const nodes = [...new Set(input.rows.flatMap((r) => [String(r.source ?? "A"), String(r.target ?? "B")]))];
  const svg = createSvg(380, 340, input.title ?? "Adjacency Matrix");
  nodes.forEach((src, ri) => {
    nodes.forEach((tgt, ci) => {
      const hit = input.rows.find((r) => String(r.source) === src && String(r.target) === tgt);
      const cell = svgEl("rect", { x: 90 + ci * 56, y: 40 + ri * 56, width: 50, height: 50, fill: hit ? colorAt(0) : "#f1f5f9", stroke: "#cbd5e1" });
      attachMarkAttrs(cell, `m-${ri}-${ci}`, `${src}-${tgt}`, `${src}→${tgt}`, hit ? hit.weight ?? 1 : 0);
      svg.appendChild(cell);
    });
  });
  return svg;
}
