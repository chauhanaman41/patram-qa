import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

// Compact stylized offline India demo boundary boxes (explicitly non-authoritative demo polygons)
const DEMO_INDIA_REGIONS: Record<string, string> = {
  PB: "210,60 250,60 245,105 205,100",
  MH: "190,175 265,175 255,235 185,225",
  KL: "215,275 245,275 240,335 210,330",
  GJ: "135,145 190,145 185,205 130,195",
  TN: "245,270 295,265 285,335 240,335",
  WB: "330,130 370,130 365,200 325,195",
};

function projectIndia(lon: number, lat: number): [number, number] {
  const x = linearScale(68, 97, 80, 420)(lon);
  const y = linearScale(37, 8, 30, 340)(lat);
  return [x, y];
}

export function renderChoropleth(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Choropleth Map (offline demo boundaries)");
  const byCode = new Map(input.rows.map((r) => [String(r.geo_code ?? ""), r]));
  const maxV = Math.max(1, ...input.rows.map((r) => Number(r.value ?? 0)));
  Object.entries(DEMO_INDIA_REGIONS).forEach(([code, pts], idx) => {
    const row = byCode.get(code);
    const v = row ? Number(row.value ?? 0) : null;
    const poly = svgEl("polygon", {
      points: pts,
      fill: v === null ? "#f3f4f6" : `rgba(0,114,178,${0.2 + 0.75 * (v / maxV)})`,
      stroke: "#334155",
      "stroke-width": 1.5,
      "stroke-dasharray": v === null ? "3,3" : "",
    });
    attachMarkAttrs(poly, `m-${code}`, String(row?.row_id ?? code), code, v ?? "unmatched");
    svg.appendChild(poly);
    svg.appendChild(svgEl("text", { x: Number(pts.split(",")[0]) + 18, y: Number(pts.split(" ")[0].split(",")[1]) + 28, "font-size": 10 }, code));
    void idx;
  });
  return svg;
}

export function renderProportionalSymbol(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Proportional Symbol Map");
  const maxW = Math.max(1, ...input.rows.map((r) => Number(r.weight ?? r.value ?? 1)));
  svg.appendChild(svgEl("rect", { x: 40, y: 20, width: 400, height: 330, fill: "#f8fafc", stroke: "#cbd5e1" }));
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const wt = Math.max(0, Number(r.weight ?? r.value ?? 1));
    const c = svgEl("circle", { cx: x, cy: y, r: Math.max(5, Math.sqrt(wt / maxW) * 32), fill: colorAt(i), opacity: 0.65, stroke: "#111827" });
    attachMarkAttrs(c, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), wt);
    svg.appendChild(c);
  });
  return svg;
}

export function renderPointMap(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Point / Pin Map");
  svg.appendChild(svgEl("rect", { x: 40, y: 20, width: 400, height: 330, fill: "#f8fafc", stroke: "#cbd5e1" }));
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const pin = svgEl("circle", { cx: x, cy: y, r: 7, fill: colorAt(1), stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(pin, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), `${r.lat},${r.lon}`);
    svg.appendChild(pin);
  });
  return svg;
}

export function renderHeatMap(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Heat / Density Map");
  svg.appendChild(svgEl("rect", { x: 40, y: 20, width: 400, height: 330, fill: "#0f172a" }));
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const blob = svgEl("circle", { cx: x, cy: y, r: 44, fill: "#f97316", opacity: 0.35 });
    attachMarkAttrs(blob, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), r.weight ?? 1);
    svg.appendChild(blob);
  });
  return svg;
}

export function renderFlowMap(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Flow / Origin-Destination Map");
  svg.appendChild(svgEl("rect", { x: 40, y: 20, width: 400, height: 330, fill: "#f8fafc", stroke: "#cbd5e1" }));
  input.rows.forEach((r, i) => {
    const [x1, y1] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const [x2, y2] = projectIndia(Number(r.dest_lon ?? 73), Number(r.dest_lat ?? 19));
    const arc = svgEl("path", { d: `M ${x1} ${y1} Q ${(x1 + x2) / 2} ${Math.min(y1, y2) - 45} ${x2} ${y2}`, fill: "none", stroke: colorAt(i), "stroke-width": Math.max(2, Number(r.weight ?? 10) / 15) });
    attachMarkAttrs(arc, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), r.weight ?? 1);
    svg.appendChild(arc);
  });
  return svg;
}

export function renderHexbinMap(input: RenderInput): Element {
  const svg = createSvg(480, 370, input.title ?? "Hexbin / Grid Map");
  const r = 24;
  input.rows.forEach((row, i) => {
    const [cx, cy] = projectIndia(Number(row.lon ?? 77), Number(row.lat ?? 20));
    const pts = Array.from({ length: 6 }, (_, k) => {
      const a = (Math.PI / 3) * k;
      return `${cx + r * Math.cos(a)},${cy + r * Math.sin(a)}`;
    }).join(" ");
    const hex = svgEl("polygon", { points: pts, fill: colorAt(0), opacity: 0.75, stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(hex, `m${i + 1}`, String(row.row_id ?? `r${i + 1}`), String(row.label ?? i), row.weight ?? 1);
    svg.appendChild(hex);
  });
  return svg;
}

export function renderCartogram(input: RenderInput): Element {
  const svg = createSvg(480, 340, input.title ?? "Noncontiguous Area Cartogram");
  const maxW = Math.max(1, ...input.rows.map((r) => Number(r.weight ?? r.value ?? 1)));
  input.rows.forEach((r, i) => {
    const side = Math.max(24, Math.sqrt(Math.max(0, Number(r.weight ?? r.value ?? 1)) / maxW) * 110);
    const rect = svgEl("rect", { x: 60 + i * 130, y: 160 - side / 2, width: side, height: side, fill: colorAt(i), stroke: "#111827" });
    attachMarkAttrs(rect, `m${i + 1}`, String(r.geo_code ?? i), String(r.label ?? r.geo_code), r.weight ?? r.value);
    svg.appendChild(rect);
  });
  return svg;
}

export function renderIsopleth(input: RenderInput): Element {
  const svg = createSvg(480, 340, input.title ?? "Isopleth / Contour Map");
  [120, 88, 56, 28].forEach((rad, i) => {
    const ring = svgEl("ellipse", { cx: 240, cy: 170, rx: rad * 1.4, ry: rad, fill: `rgba(0,114,178,${0.18 + i * 0.16})`, stroke: "#0072B2" });
    attachMarkAttrs(ring, `m-contour-${i}`, `c${i}`, `Contour ${i + 1}`, input.rows[i]?.value ?? rad);
    svg.appendChild(ring);
  });
  return svg;
}
