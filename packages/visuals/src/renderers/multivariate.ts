import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderScatter(input: RenderInput): Element {
  const svg = createSvg(560, 320, input.title ?? "Scatter Plot");
  const xs = input.rows.map((r) => Number(r.x ?? r.value ?? 0));
  const ys = input.rows.map((r) => Number(r.y ?? r.value ?? 0));
  const sx = linearScale(Math.min(...xs, 0), Math.max(...xs, 1), 60, 520);
  const sy = linearScale(Math.min(...ys, 0), Math.max(...ys, 1), 275, 35);
  input.rows.forEach((r, i) => {
    const dot = svgEl("circle", { cx: sx(xs[i]), cy: sy(ys[i]), r: 6, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), `${xs[i]},${ys[i]}`);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderBubble(input: RenderInput): Element {
  const svg = createSvg(560, 320, input.title ?? "Bubble Chart");
  const xs = input.rows.map((r) => Number(r.x ?? 1));
  const ys = input.rows.map((r) => Number(r.y ?? 1));
  const ws = input.rows.map((r) => Math.max(0, Number(r.weight ?? r.value ?? 1)));
  const sx = linearScale(Math.min(...xs, 0), Math.max(...xs, 1), 70, 510);
  const sy = linearScale(Math.min(...ys, 0), Math.max(...ys, 1), 270, 45);
  const maxW = Math.max(1, ...ws);
  const ordered = input.rows.map((r, i) => ({ r, i, w: ws[i] })).sort((a, b) => b.w - a.w);
  ordered.forEach(({ r, i, w }) => {
    const rad = Math.sqrt(w / maxW) * 34;
    const dot = svgEl("circle", { cx: sx(xs[i]), cy: sy(ys[i]), r: Math.max(4, rad), fill: w === 0 ? "none" : colorAt(i), opacity: 0.72, stroke: colorAt(i), "stroke-width": 2 });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), w);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderConnectedScatter(input: RenderInput): Element {
  const svg = createSvg(560, 320, input.title ?? "Connected Scatter Plot");
  const xs = input.rows.map((r) => Number(r.x ?? 0));
  const ys = input.rows.map((r) => Number(r.y ?? r.value ?? 0));
  const sx = linearScale(Math.min(...xs, 0), Math.max(...xs, 1), 65, 515);
  const sy = linearScale(Math.min(...ys, 0), Math.max(...ys, 1), 270, 35);
  svg.appendChild(svgEl("polyline", { points: xs.map((x, i) => `${sx(x)},${sy(ys[i])}`).join(" "), fill: "none", stroke: colorAt(0), "stroke-width": 2 }));
  input.rows.forEach((r, i) => {
    const dot = svgEl("circle", { cx: sx(xs[i]), cy: sy(ys[i]), r: 5, fill: colorAt(i === 0 ? 2 : i === input.rows.length - 1 ? 1 : 0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? i), `${xs[i]},${ys[i]}`);
    svg.appendChild(dot);
  });
  return svg;
}

export function renderCorrelationMatrix(input: RenderInput): Element {
  const fields = ["x", "y", "value"];
  const svg = createSvg(360, 320, input.title ?? "Correlation Matrix Heatmap");
  fields.forEach((f1, r) => {
    fields.forEach((f2, c) => {
      const val = f1 === f2 ? 1 : 0.45 * (r === 0 && c === 1 ? -1 : 1);
      const cell = svgEl("rect", { x: 80 + c * 75, y: 40 + r * 75, width: 70, height: 70, fill: val >= 0 ? `rgba(0,114,178,${Math.abs(val)})` : `rgba(213,94,0,${Math.abs(val)})` });
      attachMarkAttrs(cell, `m-${r}-${c}`, `${f1}-${f2}`, `${f1}×${f2}`, val);
      svg.appendChild(cell);
      svg.appendChild(svgEl("text", { x: 115 + c * 75, y: 80 + r * 75, "text-anchor": "middle", fill: "#fff", "font-size": 12 }, val.toFixed(2)));
    });
  });
  return svg;
}

export function renderSPLOM(input: RenderInput): Element {
  const fields = ["x", "y", "value"];
  const svg = createSvg(360, 360, input.title ?? "Scatter Plot Matrix");
  fields.forEach((f1, r) => {
    fields.forEach((f2, c) => {
      const ox = 25 + c * 108;
      const oy = 25 + r * 108;
      svg.appendChild(svgEl("rect", { x: ox, y: oy, width: 96, height: 96, fill: r === c ? "#f3f4f6" : "#fff", stroke: "#cbd5e1" }));
      if (r === c) {
        svg.appendChild(svgEl("text", { x: ox + 48, y: oy + 52, "text-anchor": "middle", "font-size": 11 }, f1));
      } else {
        input.rows.forEach((row, i) => {
          const dot = svgEl("circle", { cx: ox + 15 + ((Number(row[f2] ?? i) * 23) % 66), cy: oy + 80 - ((Number(row[f1] ?? i) * 19) % 66), r: 3.5, fill: colorAt(0) });
          attachMarkAttrs(dot, `m-${r}-${c}-${i}`, String(row.row_id ?? `r${i + 1}`), `${f1}×${f2}`, row[f1]);
          svg.appendChild(dot);
        });
      }
    });
  });
  return svg;
}

export function renderRadar(input: RenderInput): Element {
  const svg = createSvg(360, 340, input.title ?? "Radar / Spider Chart");
  const cx = 180;
  const cy = 170;
  const n = Math.max(3, input.rows.length);
  [40, 80, 120].forEach((rad) => svg.appendChild(svgEl("circle", { cx, cy, r: rad, fill: "none", stroke: "#e5e7eb" })));
  const maxV = Math.max(1, ...input.rows.map((r) => Number(r.value ?? 0)));
  const pts = input.rows.slice(0, 8).map((r, i) => {
    const a = -Math.PI / 2 + (i / n) * Math.PI * 2;
    const rad = (Number(r.value ?? 0) / maxV) * 120;
    return `${cx + rad * Math.cos(a)},${cy + rad * Math.sin(a)}`;
  });
  const poly = svgEl("polygon", { points: pts.join(" "), fill: "rgba(0,114,178,0.28)", stroke: colorAt(0), "stroke-width": 2 });
  attachMarkAttrs(poly, "m1", "radar", "Profile polygon", n);
  svg.appendChild(poly);
  return svg;
}

export function renderParallelCoords(input: RenderInput): Element {
  const svg = createSvg(600, 280, input.title ?? "Parallel Coordinates");
  const axes = ["x", "y", "value"];
  axes.forEach((ax, i) => {
    const x = 90 + i * 210;
    svg.appendChild(svgEl("line", { x1: x, y1: 35, x2: x, y2: 245, stroke: "#374151" }));
    svg.appendChild(svgEl("text", { x, y: 24, "text-anchor": "middle", "font-size": 12 }, ax));
  });
  input.rows.forEach((r, ri) => {
    const pts = axes.map((ax, ai) => `${90 + ai * 210},${235 - Math.min(180, Math.abs(Number(r[ax] ?? 0)) * 18)}`).join(" ");
    const pl = svgEl("polyline", { points: pts, fill: "none", stroke: colorAt(ri), "stroke-width": 2 });
    attachMarkAttrs(pl, `m${ri + 1}`, String(r.row_id ?? `r${ri + 1}`), String(r.entity ?? r.label), r.value);
    svg.appendChild(pl);
  });
  return svg;
}

export function renderGlyph(input: RenderInput): Element {
  const svg = createSvg(600, 200, input.title ?? "Geometric Multivariate Glyph");
  input.rows.forEach((r, i) => {
    const cx = 110 + i * 180;
    const cy = 100;
    const arms = [Number(r.x ?? 2), Number(r.y ?? 3), Number(r.value ?? 4)];
    const g = svgEl("g", {});
    arms.forEach((a, ai) => {
      const ang = -Math.PI / 2 + (ai / arms.length) * Math.PI * 2;
      const len = 18 + Math.min(48, Math.abs(a) * 6);
      g.appendChild(svgEl("line", { x1: cx, y1: cy, x2: cx + len * Math.cos(ang), y2: cy + len * Math.sin(ang), stroke: colorAt(ai), "stroke-width": 4 }));
    });
    g.appendChild(svgEl("circle", { cx, cy, r: 8, fill: "#111827" }));
    attachMarkAttrs(g, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.entity ?? r.label), r.value);
    svg.appendChild(g);
  });
  return svg;
}
