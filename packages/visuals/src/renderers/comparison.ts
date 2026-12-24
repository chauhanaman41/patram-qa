import { attachMarkAttrs, colorAt, createSvg, linearScale, numericVals, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderVerticalBar(input: RenderInput): Element {
  const w = input.width ?? 640;
  const h = input.height ?? 320;
  const svg = createSvg(w, h, input.title ?? "Vertical Bar Chart");
  const vals = numericVals(input.rows);
  const lo = Math.min(0, ...vals);
  const hi = Math.max(1, ...vals);
  const sy = linearScale(lo, hi, h - 46, 28);
  const y0 = sy(0);
  const bw = (w - 90) / Math.max(1, input.rows.length);
  svg.appendChild(svgEl("line", { x1: 60, y1: y0, x2: w - 20, y2: y0, stroke: "#374151", "stroke-width": 1.2 }));
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const lbl = String(r.label ?? r.entity ?? `C${i + 1}`);
    const x = 68 + i * bw + bw * 0.12;
    const barW = Math.max(8, bw * 0.76);
    const yTop = v >= 0 ? sy(v) : y0;
    const barH = Math.max(1, Math.abs(sy(v) - y0));
    const rect = svgEl("rect", { x, y: yTop, width: barW, height: barH, fill: v < 0 ? "#D55E00" : colorAt(0) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), lbl, v);
    svg.appendChild(rect);
    svg.appendChild(svgEl("text", { x: x + barW / 2, y: v >= 0 ? yTop - 6 : yTop + barH + 13, "text-anchor": "middle", "font-size": 12 }, String(v)));
    svg.appendChild(svgEl("text", { x: x + barW / 2, y: h - 18, "text-anchor": "middle", "font-size": 11 }, lbl));
  });
  return svg;
}

export function renderHorizontalBar(input: RenderInput): Element {
  const sorted = [...input.rows].sort((a, b) => Number(b.value ?? 0) - Number(a.value ?? 0));
  const w = input.width ?? 640;
  const h = Math.max(220, sorted.length * 44 + 60);
  const svg = createSvg(w, h, input.title ?? "Horizontal Bar Chart");
  const vals = numericVals(sorted);
  const lo = Math.min(0, ...vals);
  const hi = Math.max(1, ...vals);
  const sx = linearScale(lo, hi, 140, w - 50);
  const x0 = sx(0);
  svg.appendChild(svgEl("line", { x1: x0, y1: 20, x2: x0, y2: h - 25, stroke: "#374151" }));
  sorted.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const lbl = String(r.label ?? r.entity ?? `Item ${i + 1}`);
    const y = 30 + i * 42;
    const bx = v >= 0 ? x0 : sx(v);
    const bw = Math.max(1, Math.abs(sx(v) - x0));
    const rect = svgEl("rect", { x: bx, y, width: bw, height: 26, fill: v < 0 ? "#D55E00" : colorAt(0) });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), lbl, v);
    svg.appendChild(rect);
    svg.appendChild(svgEl("text", { x: 130, y: y + 17, "text-anchor": "end", "font-size": 12 }, lbl));
    svg.appendChild(svgEl("text", { x: bx + bw + 6, y: y + 17, "font-size": 12 }, String(v)));
  });
  return svg;
}

export function renderGroupedBar(input: RenderInput): Element {
  const cats = [...new Set(input.rows.map((r) => String(r.label ?? r.entity ?? "Cat")))];
  const sers = [...new Set(input.rows.map((r) => String(r.series ?? "S1")))];
  const w = 640;
  const h = 320;
  const svg = createSvg(w, h, input.title ?? "Grouped Bar Chart");
  const hi = Math.max(1, ...numericVals(input.rows));
  const sy = linearScale(0, hi, h - 46, 28);
  const slotW = (w - 90) / Math.max(1, cats.length);
  const subW = (slotW * 0.78) / Math.max(1, sers.length);
  cats.forEach((cat, ci) => {
    const gx = 65 + ci * slotW;
    sers.forEach((ser, si) => {
      const hit = input.rows.find((r) => String(r.label ?? r.entity) === cat && String(r.series ?? "S1") === ser);
      if (hit && hit.value !== null && hit.value !== undefined) {
        const v = Number(hit.value);
        const rect = svgEl("rect", { x: gx + si * subW, y: sy(v), width: Math.max(4, subW - 2), height: Math.max(1, sy(0) - sy(v)), fill: colorAt(si) });
        attachMarkAttrs(rect, `m-${ci}-${si}`, String(hit.row_id ?? `${cat}-${ser}`), `${cat} · ${ser}`, v);
        svg.appendChild(rect);
      }
    });
    svg.appendChild(svgEl("text", { x: gx + (slotW * 0.78) / 2, y: h - 18, "text-anchor": "middle", "font-size": 11 }, cat));
  });
  return svg;
}

export function renderLollipop(input: RenderInput): Element {
  const sorted = [...input.rows].sort((a, b) => Number(b.value ?? 0) - Number(a.value ?? 0));
  const svg = createSvg(640, 320, input.title ?? "Lollipop Chart");
  const vals = numericVals(sorted);
  const sx = linearScale(Math.min(0, ...vals), Math.max(1, ...vals), 130, 590);
  const x0 = sx(0);
  svg.appendChild(svgEl("line", { x1: x0, y1: 20, x2: x0, y2: 290, stroke: "#374151" }));
  sorted.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const y = 42 + i * (230 / Math.max(1, sorted.length));
    const x = sx(v);
    svg.appendChild(svgEl("line", { x1: x0, y1: y, x2: x, y2: y, stroke: colorAt(0), "stroke-width": 2 }));
    const dot = svgEl("circle", { cx: x, cy: y, r: 6, fill: v < 0 ? "#D55E00" : colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.entity), v);
    svg.appendChild(dot);
    svg.appendChild(svgEl("text", { x: 120, y: y + 4, "text-anchor": "end", "font-size": 12 }, String(r.label ?? r.entity)));
  });
  return svg;
}

export function renderBullet(input: RenderInput): Element {
  const svg = createSvg(640, 180, input.title ?? "Bullet Chart");
  const actual = Number(input.rows[0]?.value ?? 82);
  const target = Number(input.parameters?.target ?? input.rows[0]?.target ?? 90);
  const maxV = Math.max(100, actual, target);
  const sx = linearScale(0, maxV, 80, 590);
  const bands = [maxV, maxV * 0.75, maxV * 0.5];
  bands.forEach((b, i) => {
    svg.appendChild(svgEl("rect", { x: 80, y: 60, width: sx(b) - 80, height: 48, fill: ["#e5e7eb", "#cbd5e1", "#94a3b8"][i] }));
  });
  const bar = svgEl("rect", { x: 80, y: 74, width: Math.max(1, sx(actual) - 80), height: 20, fill: colorAt(0) });
  attachMarkAttrs(bar, "m1", "actual", "Actual", actual);
  svg.appendChild(bar);
  const tick = svgEl("line", { x1: sx(target), y1: 56, x2: sx(target), y2: 112, stroke: "#111827", "stroke-width": 4 });
  attachMarkAttrs(tick, "m-target", "target", "Target", target);
  svg.appendChild(tick);
  svg.appendChild(svgEl("text", { x: 80, y: 46, "font-size": 13 }, `Actual: ${actual} · Target: ${target}`));
  return svg;
}

export function renderDotPlot(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Cleveland Dot Plot");
  const vals = numericVals(input.rows);
  const sx = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 130, 590);
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const y = 38 + i * (230 / Math.max(1, input.rows.length));
    svg.appendChild(svgEl("line", { x1: 130, y1: y, x2: 590, y2: y, stroke: "#e5e7eb", "stroke-dasharray": "2,3" }));
    const dot = svgEl("circle", { cx: sx(v), cy: y, r: 6, fill: colorAt(0) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.entity), v);
    svg.appendChild(dot);
    svg.appendChild(svgEl("text", { x: 120, y: y + 4, "text-anchor": "end", "font-size": 12 }, String(r.label ?? r.entity)));
  });
  return svg;
}

export function renderDumbbell(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Dumbbell Chart");
  const byEnt = new Map<string, { period: string; value: number; rowId: string }[]>();
  input.rows.forEach((r, i) => {
    const ent = String(r.entity ?? r.label ?? "Entity");
    byEnt.set(ent, [...(byEnt.get(ent) ?? []), { period: String(r.period ?? r.time ?? i), value: Number(r.value ?? 0), rowId: String(r.row_id ?? `r${i + 1}`) }]);
  });
  const vals = numericVals(input.rows);
  const sx = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 130, 580);
  let idx = 0;
  for (const [ent, obs] of byEnt.entries()) {
    const y = 60 + idx * 54;
    svg.appendChild(svgEl("text", { x: 118, y: y + 4, "text-anchor": "end", "font-size": 12 }, ent));
    if (obs.length >= 2) {
      const a = obs[0];
      const b = obs[obs.length - 1];
      const delta = b.value - a.value;
      const line = svgEl("line", { x1: sx(a.value), y1: y, x2: sx(b.value), y2: y, stroke: "#475569", "stroke-width": 3 });
      attachMarkAttrs(line, `m-conn-${idx}`, `${a.rowId},${b.rowId}`, `${ent} delta`, delta);
      svg.appendChild(line);
      const d1 = svgEl("circle", { cx: sx(a.value), cy: y, r: 7, fill: colorAt(0) });
      attachMarkAttrs(d1, `m-a-${idx}`, a.rowId, `${ent} ${a.period}`, a.value);
      const d2 = svgEl("circle", { cx: sx(b.value), cy: y, r: 7, fill: colorAt(1) });
      attachMarkAttrs(d2, `m-b-${idx}`, b.rowId, `${ent} ${b.period}`, b.value);
      svg.appendChild(d1);
      svg.appendChild(d2);
      svg.appendChild(svgEl("text", { x: (sx(a.value) + sx(b.value)) / 2, y: y - 12, "text-anchor": "middle", "font-size": 11 }, `Δ ${delta >= 0 ? "+" : ""}${delta}`));
    }
    idx += 1;
  }
  return svg;
}

export function renderTornado(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Tornado / Paired Bar Chart");
  const cx = 320;
  const maxAbs = Math.max(1, ...input.rows.map((r) => Math.max(Math.abs(Number(r.left ?? r.value ?? 0)), Math.abs(Number(r.right ?? r.value ?? 0)))));
  const scale = linearScale(0, maxAbs, 0, 230);
  svg.appendChild(svgEl("line", { x1: cx, y1: 20, x2: cx, y2: 260, stroke: "#374151" }));
  input.rows.forEach((r, i) => {
    const lv = Math.abs(Number(r.left ?? r.value ?? 0));
    const rv = Math.abs(Number(r.right ?? r.value ?? 0));
    const y = 36 + i * 44;
    const rl = svgEl("rect", { x: cx - 35 - scale(lv), y, width: scale(lv), height: 24, fill: colorAt(0) });
    const rr = svgEl("rect", { x: cx + 35, y, width: scale(rv), height: 24, fill: colorAt(1) });
    attachMarkAttrs(rl, `m-l-${i}`, String(r.row_id ?? `r${i}`), `${r.label} L`, lv);
    attachMarkAttrs(rr, `m-r-${i}`, String(r.row_id ?? `r${i}`), `${r.label} R`, rv);
    svg.appendChild(rl);
    svg.appendChild(rr);
    svg.appendChild(svgEl("text", { x: cx, y: y + 16, "text-anchor": "middle", "font-size": 11 }, String(r.label ?? r.entity)));
  });
  return svg;
}

export function renderSlopegraph(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Slopegraph");
  const vals = numericVals(input.rows);
  const sy = linearScale(Math.min(...vals, 0), Math.max(...vals, 1), 250, 40);
  svg.appendChild(svgEl("line", { x1: 180, y1: 30, x2: 180, y2: 260, stroke: "#9ca3af" }));
  svg.appendChild(svgEl("line", { x1: 460, y1: 30, x2: 460, y2: 260, stroke: "#9ca3af" }));
  const byEnt = new Map<string, number[]>();
  input.rows.forEach((r) => {
    const k = String(r.entity ?? r.label ?? "E");
    byEnt.set(k, [...(byEnt.get(k) ?? []), Number(r.value ?? 0)]);
  });
  let idx = 0;
  for (const [ent, arr] of byEnt.entries()) {
    const v0 = arr[0] ?? 0;
    const v1 = arr[arr.length - 1] ?? v0;
    const line = svgEl("line", { x1: 180, y1: sy(v0), x2: 460, y2: sy(v1), stroke: colorAt(idx), "stroke-width": 2.5 });
    attachMarkAttrs(line, `m${idx + 1}`, ent, ent, `${v0}→${v1}`);
    svg.appendChild(line);
    svg.appendChild(svgEl("text", { x: 170, y: sy(v0) + 4, "text-anchor": "end", "font-size": 11 }, `${ent} ${v0}`));
    svg.appendChild(svgEl("text", { x: 470, y: sy(v1) + 4, "font-size": 11 }, `${v1}`));
    idx += 1;
  }
  return svg;
}

export function renderBump(input: RenderInput): Element {
  const svg = createSvg(640, 300, input.title ?? "Bump Chart");
  const sorted = [...input.rows].sort((a, b) => Number(b.value ?? 0) - Number(a.value ?? 0));
  sorted.forEach((r, i) => {
    const y = 55 + i * 50;
    const dot = svgEl("circle", { cx: 200 + i * 110, cy: y, r: 9, fill: colorAt(i) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.entity ?? r.label), i + 1);
    svg.appendChild(dot);
    svg.appendChild(svgEl("text", { x: 200 + i * 110, y: y + 4, "text-anchor": "middle", fill: "#fff", "font-size": 10 }, String(i + 1)));
  });
  return svg;
}

export function renderIsotype(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Isotype Pictorial Unit Chart");
  const unitPerIcon = Number(input.parameters?.unit_per_icon ?? 100);
  input.rows.forEach((r, ri) => {
    const raw = Math.max(0, Number(r.value ?? 0));
    const count = raw / Math.max(1, unitPerIcon);
    const full = Math.floor(count);
    const frac = count - full;
    const y = 48 + ri * 52;
    svg.appendChild(svgEl("text", { x: 110, y: y + 14, "text-anchor": "end", "font-size": 12 }, String(r.label ?? r.entity)));
    for (let k = 0; k < Math.min(20, full); k += 1) {
      const icon = svgEl("rect", { x: 125 + k * 24, y, width: 18, height: 18, rx: 3, fill: colorAt(ri) });
      attachMarkAttrs(icon, `m${ri}-${k}`, String(r.row_id ?? `r${ri}`), String(r.label), unitPerIcon);
      svg.appendChild(icon);
    }
    if (frac > 0.01) {
      const partial = svgEl("rect", { x: 125 + Math.min(20, full) * 24, y, width: 18 * frac, height: 18, rx: 2, fill: colorAt(ri) });
      partial.setAttribute("data-fractional", frac.toFixed(2));
      attachMarkAttrs(partial, `m${ri}-frac`, String(r.row_id ?? `r${ri}`), String(r.label), Number((frac * unitPerIcon).toFixed(2)));
      svg.appendChild(partial);
    }
  });
  return svg;
}

export function renderRadialBar(input: RenderInput): Element {
  const svg = createSvg(400, 400, input.title ?? "Radial Bar Chart");
  const cx = 200;
  const cy = 200;
  const maxV = Math.max(1, ...numericVals(input.rows));
  const tracks = input.rows.slice(0, 8);
  tracks.forEach((r, i) => {
    const v = Math.max(0, Number(r.value ?? 0));
    const rad = 45 + i * 18;
    const sweep = (v / maxV) * Math.PI * 1.65;
    const x1 = cx + rad * Math.cos(-Math.PI / 2);
    const y1 = cy + rad * Math.sin(-Math.PI / 2);
    const x2 = cx + rad * Math.cos(-Math.PI / 2 + sweep);
    const y2 = cy + rad * Math.sin(-Math.PI / 2 + sweep);
    const large = sweep > Math.PI ? 1 : 0;
    const path = svgEl("path", { d: `M ${x1} ${y1} A ${rad} ${rad} 0 ${large} 1 ${x2} ${y2}`, fill: "none", stroke: colorAt(i), "stroke-width": 11, "stroke-linecap": "round" });
    attachMarkAttrs(path, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.entity), v);
    svg.appendChild(path);
  });
  return svg;
}
