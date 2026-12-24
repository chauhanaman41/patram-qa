import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

export function renderGantt(input: RenderInput): Element {
  const svg = createSvg(640, 260, input.title ?? "Gantt Chart");
  input.rows.forEach((r, i) => {
    const y = 40 + i * 52;
    const isMilestone = r.start && r.end && r.start === r.end;
    const x1 = 150 + i * 90;
    const shape = isMilestone
      ? svgEl("polygon", { points: `${x1 + 12},${y} ${x1 + 24},${y + 12} ${x1 + 12},${y + 24} ${x1},${y + 12}`, fill: colorAt(1) })
      : svgEl("rect", { x: x1, y, width: 180, height: 24, rx: 4, fill: colorAt(0) });
    attachMarkAttrs(shape, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), `${r.start}..${r.end}`);
    svg.appendChild(shape);
    svg.appendChild(svgEl("text", { x: 140, y: y + 16, "text-anchor": "end", "font-size": 12 }, String(r.label ?? i)));
  });
  return svg;
}

export function renderMilestoneTimeline(input: RenderInput): Element {
  const svg = createSvg(640, 200, input.title ?? "Milestone Timeline");
  svg.appendChild(svgEl("line", { x1: 60, y1: 110, x2: 580, y2: 110, stroke: "#334155", "stroke-width": 3 }));
  const sx = linearScale(0, Math.max(1, input.rows.length - 1), 80, 560);
  input.rows.forEach((r, i) => {
    const x = sx(i);
    const dot = svgEl("circle", { cx: x, cy: 110, r: 8, fill: colorAt(i) });
    attachMarkAttrs(dot, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.time ?? r.label), r.label ?? "");
    svg.appendChild(dot);
    svg.appendChild(svgEl("text", { x, y: i % 2 === 0 ? 82 : 148, "text-anchor": "middle", "font-size": 11 }, String(r.label ?? r.time)));
  });
  return svg;
}

export function renderRoadmap(input: RenderInput): Element {
  const svg = createSvg(640, 240, input.title ?? "Swimlane Roadmap");
  input.rows.forEach((r, i) => {
    const y = 30 + i * 70;
    svg.appendChild(svgEl("rect", { x: 20, y, width: 600, height: 56, fill: i % 2 === 0 ? "#f8fafc" : "#f1f5f9", stroke: "#cbd5e1" }));
    const bar = svgEl("rect", { x: 160 + i * 60, y: y + 14, width: 220, height: 28, rx: 6, fill: colorAt(i) });
    attachMarkAttrs(bar, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.role ?? r.label), String(r.label));
    svg.appendChild(bar);
    svg.appendChild(svgEl("text", { x: 32, y: y + 32, "font-size": 12 }, String(r.role ?? r.label)));
  });
  return svg;
}

export function renderWordCloud(input: RenderInput): Element {
  const svg = createSvg(600, 240, input.title ?? "Word Cloud");
  const maxW = Math.max(1, ...input.rows.map((r) => Number(r.weight ?? r.value ?? 1)));
  input.rows.forEach((r, i) => {
    const size = 14 + (Number(r.weight ?? r.value ?? 1) / maxW) * 28;
    const t = svgEl("text", { x: 120 + (i % 3) * 180, y: 80 + Math.floor(i / 3) * 65, "text-anchor": "middle", "font-size": size, fill: colorAt(i), "font-weight": 700 }, String(r.label ?? r.text ?? `word${i}`));
    attachMarkAttrs(t, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.text), r.weight ?? r.value);
    svg.appendChild(t);
  });
  return svg;
}

export function renderPhraseNet(input: RenderInput): Element {
  const svg = createSvg(600, 260, input.title ?? "Phrase Net / Co-Occurrence Graph");
  input.rows.forEach((r, i) => {
    const x1 = 130 + i * 70;
    const x2 = x1 + 140;
    const y = 80 + i * 50;
    const ln = svgEl("line", { x1, y1: y, x2, y2: y, stroke: colorAt(i), "stroke-width": Math.max(2, Number(r.weight ?? 2) / 10) });
    attachMarkAttrs(ln, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}–${r.target}`, r.weight ?? 1);
    svg.appendChild(ln);
    svg.appendChild(svgEl("text", { x: x1 - 6, y: y + 4, "text-anchor": "end", "font-size": 12 }, String(r.source ?? "A")));
    svg.appendChild(svgEl("text", { x: x2 + 6, y: y + 4, "font-size": 12 }, String(r.target ?? "B")));
  });
  return svg;
}

export function renderDocHeatmap(input: RenderInput): Element {
  const svg = createSvg(600, 220, input.title ?? "Document Heat / Citation Map");
  const maxV = Math.max(1, ...input.rows.map((r) => Number(r.value ?? 1)));
  input.rows.forEach((r, i) => {
    const v = Number(r.value ?? 0);
    const cell = svgEl("rect", { x: 60 + i * 68, y: 60, width: 60, height: 80, fill: `rgba(0,114,178,${0.15 + 0.8 * (v / maxV)})`, stroke: "#cbd5e1" });
    attachMarkAttrs(cell, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? `p${i + 1}`), v);
    svg.appendChild(cell);
    svg.appendChild(svgEl("text", { x: 90 + i * 68, y: 162, "text-anchor": "middle", "font-size": 11 }, String(r.label ?? `p${i + 1}`)));
  });
  return svg;
}

export function renderKWIC(input: RenderInput): Element {
  const wrap = document.createElement("div");
  wrap.className = "v-093-kwic";
  input.rows.forEach((r, i) => {
    const row = document.createElement("div");
    row.style.display = "grid";
    row.style.gridTemplateColumns = "1fr auto 1fr";
    row.style.gap = "10px";
    row.style.padding = "6px 0";
    row.style.borderBottom = "1px solid #e5e7eb";
    const left = document.createElement("span");
    left.style.textAlign = "right";
    left.textContent = String(r.left ?? "");
    const kw = document.createElement("mark");
    kw.textContent = String(r.keyword ?? r.label ?? "");
    kw.style.fontWeight = "700";
    const right = document.createElement("span");
    right.textContent = String(r.right ?? "");
    row.append(left, kw, right);
    attachMarkAttrs(row, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), kw.textContent, kw.textContent);
    wrap.appendChild(row);
  });
  return wrap;
}

export function renderERDiagram(input: RenderInput): Element {
  const svg = createSvg(620, 260, input.title ?? "Entity-Relationship Diagram");
  input.rows.forEach((r, i) => {
    const x = 40 + i * 190;
    const box = svgEl("rect", { x, y: 60, width: 150, height: 110, rx: 4, fill: "#fff", stroke: "#334155", "stroke-width": 2 });
    attachMarkAttrs(box, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.source ?? r.label), "entity");
    svg.appendChild(box);
    svg.appendChild(svgEl("rect", { x, y: 60, width: 150, height: 28, fill: colorAt(0) }));
    svg.appendChild(svgEl("text", { x: x + 75, y: 79, "text-anchor": "middle", fill: "#fff", "font-size": 12 }, String(r.source ?? r.label)));
    svg.appendChild(svgEl("text", { x: x + 10, y: 110, "font-size": 10 }, "PK id : UUID"));
    svg.appendChild(svgEl("text", { x: x + 10, y: 130, "font-size": 10 }, `FK ${String(r.target ?? "ref")}_id`));
  });
  return svg;
}
