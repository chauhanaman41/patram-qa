import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput, VisualRow } from "../types.js";

function nodePositions(rows: VisualRow[], w = 620, h = 280): { nodes: string[]; pos: Map<string, [number, number]> } {
  const nodes = [...new Set(rows.flatMap((r) => [String(r.source ?? "A"), String(r.target ?? "B")]))];
  const pos = new Map<string, [number, number]>();
  nodes.forEach((n, i) => {
    const x = 90 + (nodes.length > 1 ? (i / (nodes.length - 1)) * (w - 180) : (w - 180) / 2);
    const y = h / 2 + (i % 2 === 0 ? -24 : 24);
    pos.set(n, [x, y]);
  });
  return { nodes, pos };
}

export function renderFlowchart(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Flowchart");
  const { nodes, pos } = nodePositions(input.rows);
  input.rows.forEach((r, i) => {
    const [x1, y1] = pos.get(String(r.source ?? "A")) ?? [100, 140];
    const [x2, y2] = pos.get(String(r.target ?? "B")) ?? [300, 140];
    const edge = svgEl("path", { d: x2 < x1 ? `M ${x1} ${y1 + 20} Q ${(x1 + x2) / 2} 255 ${x2} ${y2 + 20}` : `M ${x1} ${y1} L ${x2} ${y2}`, fill: "none", stroke: "#475569", "stroke-width": 2 });
    attachMarkAttrs(edge, `m-edge-${i}`, String(r.row_id ?? `e${i}`), `${r.source}→${r.target}`, r.label ?? "");
    svg.appendChild(edge);
  });
  nodes.forEach((n, i) => {
    const [x, y] = pos.get(n) ?? [100, 140];
    const shape = i === 0 || i === nodes.length - 1 ? svgEl("rect", { x: x - 44, y: y - 18, width: 88, height: 36, rx: 18, fill: colorAt(0) }) : svgEl("polygon", { points: `${x},${y - 26} ${x + 48},${y} ${x},${y + 26} ${x - 48},${y}`, fill: colorAt(1) });
    attachMarkAttrs(shape, `m-node-${i}`, n, n, n);
    svg.appendChild(shape);
    svg.appendChild(svgEl("text", { x, y: y + 4, "text-anchor": "middle", fill: "#fff", "font-size": 11 }, n));
  });
  return svg;
}

export function renderSwimlane(input: RenderInput): Element {
  const roles = [...new Set(input.rows.map((r) => String(r.role ?? "Unassigned")))];
  const svg = createSvg(640, Math.max(200, roles.length * 80 + 40), input.title ?? "Swimlane Diagram");
  roles.forEach((role, ri) => {
    const y = 20 + ri * 78;
    svg.appendChild(svgEl("rect", { x: 20, y, width: 600, height: 70, fill: ri % 2 === 0 ? "#f8fafc" : "#f1f5f9", stroke: "#cbd5e1" }));
    svg.appendChild(svgEl("text", { x: 34, y: y + 40, "font-size": 12, "font-weight": 700 }, role));
    input.rows.filter((r) => String(r.role ?? "Unassigned") === role).forEach((r, ti) => {
      const box = svgEl("rect", { x: 150 + ti * 145, y: y + 18, width: 120, height: 34, rx: 6, fill: colorAt(ri) });
      attachMarkAttrs(box, `m-${ri}-${ti}`, String(r.row_id ?? `r${ti}`), String(r.source ?? r.label), role);
      svg.appendChild(box);
      svg.appendChild(svgEl("text", { x: 210 + ti * 145, y: y + 39, "text-anchor": "middle", fill: "#fff", "font-size": 11 }, String(r.source ?? r.label)));
    });
  });
  return svg;
}

export function renderBPMN(input: RenderInput): Element {
  const wrap = document.createElement("div");
  wrap.className = "v-061-bpmn";
  const xml = `<?xml version="1.0" encoding="UTF-8"?><definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL"><process id="proc_1" isExecutable="false">${input.rows.map((r, i) => `<task id="t${i}" name="${String(r.source ?? `Task ${i}`)}"/>`).join("")}</process></definitions>`;
  wrap.setAttribute("data-bpmn-xml", xml);
  const svg = createSvg(640, 220, input.title ?? "BPMN 2.0 Process");
  svg.appendChild(svgEl("rect", { x: 20, y: 20, width: 600, height: 180, fill: "#f8fafc", stroke: "#334155", "stroke-width": 2 }));
  svg.appendChild(svgEl("circle", { cx: 65, cy: 110, r: 16, fill: "#fff", stroke: "#009E73", "stroke-width": 3 }));
  input.rows.forEach((r, i) => {
    const x = 120 + i * 135;
    const t = svgEl("rect", { x, y: 84, width: 96, height: 52, rx: 8, fill: "#fff", stroke: colorAt(0), "stroke-width": 2 });
    attachMarkAttrs(t, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.source ?? `Task ${i}`), r.label ?? "");
    svg.appendChild(t);
    svg.appendChild(svgEl("text", { x: x + 48, y: 114, "text-anchor": "middle", "font-size": 11 }, String(r.source ?? `Task ${i}`)));
  });
  svg.appendChild(svgEl("circle", { cx: 575, cy: 110, r: 16, fill: "#fff", stroke: "#D55E00", "stroke-width": 5 }));
  wrap.appendChild(svg);
  return wrap;
}

export function renderSankey(input: RenderInput): Element {
  const svg = createSvg(640, 280, input.title ?? "Sankey Diagram");
  const maxW = Math.max(1, ...input.rows.map((r) => Number(r.weight ?? r.value ?? 1)));
  let y = 40;
  input.rows.forEach((r, i) => {
    const wt = Math.max(1, Number(r.weight ?? r.value ?? 1));
    const h = Math.max(10, (wt / maxW) * 65);
    const rib = svgEl("path", { d: `M 140 ${y + h / 2} C 300 ${y + h / 2}, 340 ${y + h / 2}, 500 ${y + h / 2}`, fill: "none", stroke: colorAt(i), "stroke-width": h, opacity: 0.72 });
    attachMarkAttrs(rib, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}→${r.target}`, wt);
    svg.appendChild(rib);
    svg.appendChild(svgEl("text", { x: 130, y: y + h / 2 + 4, "text-anchor": "end", "font-size": 11 }, String(r.source)));
    svg.appendChild(svgEl("text", { x: 510, y: y + h / 2 + 4, "font-size": 11 }, `${r.target} (${wt})`));
    y += h + 18;
  });
  return svg;
}

export function renderAlluvial(input: RenderInput): Element {
  return renderSankey({ ...input, title: input.title ?? "Alluvial Migration Diagram" });
}

export function renderSequence(input: RenderInput): Element {
  const { nodes, pos } = nodePositions(input.rows, 620, 260);
  const svg = createSvg(640, 280, input.title ?? "Sequence Diagram");
  nodes.forEach((n) => {
    const [x] = pos.get(n) ?? [100, 0];
    svg.appendChild(svgEl("rect", { x: x - 44, y: 18, width: 88, height: 28, rx: 4, fill: "#e2e8f0", stroke: "#475569" }));
    svg.appendChild(svgEl("text", { x, y: 36, "text-anchor": "middle", "font-size": 11 }, n));
    svg.appendChild(svgEl("line", { x1: x, y1: 46, x2: x, y2: 260, stroke: "#94a3b8", "stroke-dasharray": "4,4" }));
  });
  input.rows.forEach((r, i) => {
    const x1 = (pos.get(String(r.source)) ?? [100, 0])[0];
    const x2 = (pos.get(String(r.target)) ?? [300, 0])[0];
    const y = 85 + i * 48;
    const ln = svgEl("line", { x1, y1: y, x2, y2: y, stroke: colorAt(0), "stroke-width": 2 });
    attachMarkAttrs(ln, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}→${r.target}`, r.label ?? i);
    svg.appendChild(ln);
    svg.appendChild(svgEl("text", { x: (x1 + x2) / 2, y: y - 6, "text-anchor": "middle", "font-size": 10 }, String(r.label ?? `msg ${i + 1}`)));
  });
  return svg;
}

export function renderStateMachine(input: RenderInput): Element {
  const { nodes, pos } = nodePositions(input.rows);
  const svg = createSvg(640, 280, input.title ?? "State Machine Diagram");
  input.rows.forEach((r, i) => {
    const [x1, y1] = pos.get(String(r.source)) ?? [100, 140];
    const [x2, y2] = pos.get(String(r.target)) ?? [300, 140];
    const p = svgEl("path", { d: x1 === x2 ? `M ${x1} ${y1 - 18} C ${x1 - 30} ${y1 - 70}, ${x1 + 30} ${y1 - 70}, ${x1} ${y1 - 18}` : `M ${x1} ${y1} Q ${(x1 + x2) / 2} ${Math.min(y1, y2) - 45} ${x2} ${y2}`, fill: "none", stroke: colorAt(1), "stroke-width": 2 });
    attachMarkAttrs(p, `m-tr-${i}`, String(r.row_id ?? `r${i}`), `${r.source}→${r.target}`, r.label ?? "");
    svg.appendChild(p);
  });
  nodes.forEach((n, i) => {
    const [x, y] = pos.get(n) ?? [100, 140];
    const c = svgEl("circle", { cx: x, cy: y, r: 28, fill: colorAt(0) });
    attachMarkAttrs(c, `m-st-${i}`, n, n, n);
    svg.appendChild(c);
    svg.appendChild(svgEl("text", { x, y: y + 4, "text-anchor": "middle", fill: "#fff", "font-size": 10 }, n));
  });
  return svg;
}

export function renderValueStream(input: RenderInput): Element {
  const svg = createSvg(640, 240, input.title ?? "Value Stream Map");
  input.rows.forEach((r, i) => {
    const x = 40 + i * 160;
    const box = svgEl("rect", { x, y: 50, width: 120, height: 60, fill: "#fff", stroke: colorAt(0), "stroke-width": 2 });
    attachMarkAttrs(box, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? r.source), r.value ?? 0);
    svg.appendChild(box);
    svg.appendChild(svgEl("text", { x: x + 60, y: 84, "text-anchor": "middle", "font-size": 11 }, String(r.label ?? r.source)));
  });
  // Lower time ladder
  svg.appendChild(svgEl("polyline", { points: "40,180 160,180 160,150 200,150 200,180 320,180", fill: "none", stroke: "#374151", "stroke-width": 2 }));
  return svg;
}

export function renderSIPOC(input: RenderInput): Element {
  const wrap = document.createElement("div");
  wrap.className = "v-067-sipoc";
  wrap.style.display = "grid";
  wrap.style.gridTemplateColumns = "repeat(5, minmax(0, 1fr))";
  wrap.style.gap = "8px";
  ["Suppliers", "Inputs", "Process", "Outputs", "Customers"].forEach((col, ci) => {
    const box = document.createElement("div");
    box.style.border = "1px solid #cbd5e1";
    box.style.padding = "8px";
    const h = document.createElement("strong");
    h.textContent = col;
    box.appendChild(h);
    const val = input.rows[ci % Math.max(1, input.rows.length)];
    const p = document.createElement("div");
    p.textContent = val ? String(val.label ?? val.source ?? "unknown") : "unknown";
    attachMarkAttrs(box, `m${ci + 1}`, col, col, p.textContent);
    box.appendChild(p);
    wrap.appendChild(box);
  });
  return wrap;
}

export function renderDFD(input: RenderInput): Element {
  const svg = createSvg(640, 240, input.title ?? "Data Flow Diagram");
  const { pos } = nodePositions(input.rows, 620, 220);
  svg.appendChild(svgEl("rect", { x: 40, y: 90, width: 96, height: 48, fill: "#e2e8f0", stroke: "#334155" }));
  svg.appendChild(svgEl("circle", { cx: 310, cy: 114, r: 34, fill: colorAt(0) }));
  svg.appendChild(svgEl("path", { d: "M 480 90 H 590 M 480 138 H 590", fill: "none", stroke: "#334155", "stroke-width": 2 }));
  input.rows.forEach((r, i) => {
    const p1 = pos.get(String(r.source)) ?? [136, 114];
    const p2 = pos.get(String(r.target)) ?? [480, 114];
    const ln = svgEl("line", { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], stroke: colorAt(1), "stroke-width": 2 });
    attachMarkAttrs(ln, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), `${r.source}→${r.target}`, r.label ?? "");
    svg.appendChild(ln);
  });
  return svg;
}
