import { attachMarkAttrs, colorAt, createSvg, linearScale, numericVals, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

function arcPath(cx: number, cy: number, rOuter: number, rInner: number, a0: number, a1: number): string {
  const x0o = cx + rOuter * Math.cos(a0);
  const y0o = cy + rOuter * Math.sin(a0);
  const x1o = cx + rOuter * Math.cos(a1);
  const y1o = cy + rOuter * Math.sin(a1);
  const large = a1 - a0 > Math.PI ? 1 : 0;
  if (rInner <= 0) {
    return `M ${cx} ${cy} L ${x0o} ${y0o} A ${rOuter} ${rOuter} 0 ${large} 1 ${x1o} ${y1o} Z`;
  }
  const x1i = cx + rInner * Math.cos(a1);
  const y1i = cy + rInner * Math.sin(a1);
  const x0i = cx + rInner * Math.cos(a0);
  const y0i = cy + rInner * Math.sin(a0);
  return `M ${x0o} ${y0o} A ${rOuter} ${rOuter} 0 ${large} 1 ${x1o} ${y1o} L ${x1i} ${y1i} A ${rInner} ${rInner} 0 ${large} 0 ${x0i} ${y0i} Z`;
}

export function renderPie(input: RenderInput): Element {
  const svg = createSvg(400, 340, input.title ?? "Pie Chart");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0);
  let angle = -Math.PI / 2;
  input.rows.slice(0, 5).forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const span = total > 0 ? (v / total) * Math.PI * 2 : 0;
    const p = svgEl("path", { d: arcPath(200, 170, 115, 0, angle, angle + span), fill: colorAt(i), stroke: "#fff", "stroke-width": 2 });
    p.setAttribute("data-degrees", ((span * 180) / Math.PI).toFixed(2));
    attachMarkAttrs(p, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.entity), v);
    svg.appendChild(p);
    angle += span;
  });
  return svg;
}

export function renderDonut(input: RenderInput): Element {
  const svg = createSvg(400, 340, input.title ?? "Donut Chart");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0);
  let angle = -Math.PI / 2;
  input.rows.slice(0, 5).forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const span = total > 0 ? (v / total) * Math.PI * 2 : 0;
    const p = svgEl("path", { d: arcPath(200, 170, 115, 68, angle, angle + span), fill: colorAt(i), stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(p, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.entity), v);
    svg.appendChild(p);
    angle += span;
  });
  svg.appendChild(svgEl("text", { x: 200, y: 175, "text-anchor": "middle", "font-size": 22, "font-weight": 700, "data-center-total": String(total) }, String(total)));
  return svg;
}

export function renderStackedBar(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Stacked Bar Chart");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0) || 1;
  const sy = linearScale(0, total, 260, 40);
  let cur = 0;
  input.rows.forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const rect = svgEl("rect", { x: 250, y: sy(cur + v), width: 120, height: Math.max(1, sy(cur) - sy(cur + v)), fill: colorAt(i) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.series), v);
    svg.appendChild(rect);
    cur += v;
  });
  svg.appendChild(svgEl("text", { x: 310, y: sy(cur) - 8, "text-anchor": "middle", "font-size": 12 }, `Total: ${total}`));
  return svg;
}

export function renderStackedBar100(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "100% Normalized Stacked Bar");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0) || 1;
  const sy = linearScale(0, 100, 260, 40);
  let cum = 0;
  input.rows.forEach((r, i) => {
    const pct = (Math.max(0, Number(r.value ?? 0)) / total) * 100;
    const rect = svgEl("rect", { x: 250, y: sy(cum + pct), width: 120, height: Math.max(1, sy(cum) - sy(cum + pct)), fill: colorAt(i) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label), `${pct.toFixed(1)}%`);
    svg.appendChild(rect);
    cum += pct;
  });
  return svg;
}

export function renderMarimekko(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Marimekko Chart");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0) || 1;
  let x = 60;
  input.rows.forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const w = (v / total) * 520;
    const rect = svgEl("rect", { x, y: 40, width: Math.max(4, w), height: 220, fill: colorAt(i), stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label), v);
    svg.appendChild(rect);
    x += w;
  });
  return svg;
}

export function renderWaffle(input: RenderInput): Element {
  const svg = createSvg(300, 300, input.title ?? "Waffle Chart (10×10)");
  const total = input.rows.reduce((s, r) => s + Math.max(0, Number(r.value ?? 0)), 0) || 1;
  const exact = input.rows.map((r, idx) => ({ idx, label: String(r.label ?? idx), pct: (Math.max(0, Number(r.value ?? 0)) / total) * 100 }));
  const counts = exact.map((e) => Math.floor(e.pct));
  let rem = 100 - counts.reduce((a, b) => a + b, 0);
  const order = exact.map((e, i) => ({ i, frac: e.pct - counts[i] })).sort((a, b) => b.frac - a.frac || a.i - b.i);
  for (let k = 0; k < rem; k += 1) counts[order[k % order.length].i] += 1;
  let cell = 0;
  counts.forEach((cnt, gi) => {
    for (let k = 0; k < cnt && cell < 100; k += 1) {
      const col = cell % 10;
      const row = Math.floor(cell / 10);
      const sq = svgEl("rect", { x: 20 + col * 26, y: 20 + row * 26, width: 22, height: 22, rx: 3, fill: colorAt(gi) });
      sq.setAttribute("data-waffle-group", exact[gi].label);
      attachMarkAttrs(sq, `m-cell-${cell}`, String(gi), exact[gi].label, 1);
      svg.appendChild(sq);
      cell += 1;
    }
  });
  return svg;
}

export function renderWaterfall(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Waterfall Chart");
  let run = 0;
  const steps: { label: string; start: number; end: number; delta: number; kind: string }[] = [];
  input.rows.forEach((r, i) => {
    const d = Number(r.value ?? 0);
    const kind = String(r.kind ?? (i === 0 ? "total" : "delta"));
    if (kind === "total") {
      steps.push({ label: String(r.label ?? i), start: 0, end: d, delta: d, kind });
      run = d;
    } else {
      steps.push({ label: String(r.label ?? i), start: run, end: run + d, delta: d, kind });
      run += d;
    }
  });
  steps.push({ label: "Closing", start: 0, end: run, delta: run, kind: "total" });
  const maxV = Math.max(1, ...steps.flatMap((s) => [s.start, s.end]));
  const sy = linearScale(Math.min(0, ...steps.flatMap((s) => [s.start, s.end])), maxV, 255, 35);
  const bw = 500 / Math.max(1, steps.length);
  steps.forEach((st, i) => {
    const yTop = Math.min(sy(st.start), sy(st.end));
    const h = Math.max(2, Math.abs(sy(st.end) - sy(st.start)));
    const rect = svgEl("rect", { x: 70 + i * bw + 8, y: yTop, width: bw - 16, height: h, fill: st.kind === "total" ? colorAt(0) : st.delta >= 0 ? "#009E73" : "#D55E00" });
    attachMarkAttrs(rect, `m${i + 1}`, st.label, st.label, st.delta);
    svg.appendChild(rect);
    svg.appendChild(svgEl("text", { x: 70 + i * bw + bw / 2, y: 278, "text-anchor": "middle", "font-size": 11 }, st.label));
  });
  return svg;
}

export function renderFunnel(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Funnel Chart");
  const maxV = Math.max(1, ...numericVals(input.rows));
  const cx = 320;
  input.rows.forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const w = (v / maxV) * 440;
    const y = 30 + i * 56;
    const rect = svgEl("rect", { x: cx - w / 2, y, width: Math.max(8, w), height: 40, rx: 4, fill: colorAt(i) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label), v);
    svg.appendChild(rect);
    svg.appendChild(svgEl("text", { x: cx, y: y + 24, "text-anchor": "middle", fill: "#fff", "font-size": 12 }, `${r.label}: ${v}`));
  });
  return svg;
}
