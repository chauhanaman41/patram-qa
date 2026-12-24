import indiaGeo from "../assets/india_admin1_ne10m.json" with { type: "json" };
import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

interface GeoFeature {
  type: string;
  properties: { code: string; name: string; iso?: string };
  geometry: { type: string; coordinates: unknown };
}

const INDIA_FEATURES = (indiaGeo as unknown as { features: GeoFeature[] }).features;

function projectIndia(lon: number, lat: number): [number, number] {
  const x = linearScale(68, 97.5, 50, 430)(lon);
  const y = linearScale(37.2, 6.5, 22, 348)(lat);
  return [x, y];
}

function ringToPath(ring: number[][]): string {
  return ring
    .map(([lon, lat], idx) => {
      const [x, y] = projectIndia(lon, lat);
      return `${idx === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ") + " Z";
}

function geomToPath(geom: { type: string; coordinates: unknown }): string {
  if (geom.type === "Polygon") {
    return (geom.coordinates as number[][][]).map(ringToPath).join(" ");
  }
  if (geom.type === "MultiPolygon") {
    return (geom.coordinates as number[][][][]).flat().map(ringToPath).join(" ");
  }
  return "";
}

function appendIndiaBackdrop(svg: SVGSVGElement): void {
  const g = svgEl("g", { class: "india-basemap", "data-source": "Natural Earth 1:10m Admin-1 (CC0)" });
  INDIA_FEATURES.forEach((f) => {
    const d = geomToPath(f.geometry);
    if (!d) return;
    g.appendChild(svgEl("path", { d, fill: "#f1f5f9", stroke: "#94a3b8", "stroke-width": 0.7 }));
  });
  svg.appendChild(g);
}

export function renderChoropleth(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Choropleth Map (Natural Earth 1:10m CC0)");
  svg.setAttribute("data-map-source", "Natural Earth 1:10m Admin-1 (Public Domain / CC0)");
  const byCode = new Map(input.rows.map((r) => [String(r.geo_code ?? "").toUpperCase(), r]));
  const maxV = Math.max(1, ...input.rows.map((r) => Number(r.value ?? 0)));
  INDIA_FEATURES.forEach((f) => {
    const code = (f.properties.code || "").toUpperCase();
    const row = byCode.get(code);
    const v = row ? Number(row.value ?? 0) : null;
    const d = geomToPath(f.geometry);
    if (!d) return;
    const path = svgEl("path", {
      d,
      fill: v === null ? "#e2e8f0" : `rgba(0,114,178,${0.22 + 0.74 * (v / maxV)})`,
      stroke: "#334155",
      "stroke-width": 0.9,
      "stroke-dasharray": v === null ? "2,2" : "",
    });
    attachMarkAttrs(path, `m-${code || f.properties.name}`, String(row?.row_id ?? code), f.properties.name || code, v ?? "unmatched");
    svg.appendChild(path);
  });
  svg.appendChild(
    svgEl("text", { x: 10, y: 370, "font-size": 9, fill: "#64748b" }, "Boundaries: Natural Earth 1:10m Admin-1 (CC0 Public Domain)"),
  );
  return svg;
}

export function renderProportionalSymbol(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Proportional Symbol Map");
  appendIndiaBackdrop(svg);
  const maxW = Math.max(1, ...input.rows.map((r) => Number(r.weight ?? r.value ?? 1)));
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const wt = Math.max(0, Number(r.weight ?? r.value ?? 1));
    const c = svgEl("circle", { cx: x, cy: y, r: Math.max(5, Math.sqrt(wt / maxW) * 28), fill: colorAt(i), opacity: 0.72, stroke: "#0f172a" });
    attachMarkAttrs(c, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), wt);
    svg.appendChild(c);
  });
  return svg;
}

export function renderPointMap(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Point / Pin Map");
  appendIndiaBackdrop(svg);
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const pin = svgEl("circle", { cx: x, cy: y, r: 6.5, fill: "#f2551d", stroke: "#fff", "stroke-width": 2 });
    attachMarkAttrs(pin, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), `${r.lat},${r.lon}`);
    svg.appendChild(pin);
  });
  return svg;
}

export function renderHeatMap(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Heat / Density Map");
  svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 480, height: 380, fill: "#0f1115" }));
  INDIA_FEATURES.forEach((f) => {
    const d = geomToPath(f.geometry);
    if (d) svg.appendChild(svgEl("path", { d, fill: "#181b21", stroke: "#334155", "stroke-width": 0.6 }));
  });
  input.rows.forEach((r, i) => {
    const [x, y] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const blob = svgEl("circle", { cx: x, cy: y, r: 38, fill: "#f2551d", opacity: 0.35 });
    attachMarkAttrs(blob, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), r.weight ?? 1);
    svg.appendChild(blob);
  });
  return svg;
}

export function renderFlowMap(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Flow / Origin-Destination Map");
  appendIndiaBackdrop(svg);
  input.rows.forEach((r, i) => {
    const [x1, y1] = projectIndia(Number(r.lon ?? 77), Number(r.lat ?? 20));
    const [x2, y2] = projectIndia(Number(r.dest_lon ?? 73), Number(r.dest_lat ?? 19));
    const arc = svgEl("path", {
      d: `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${((x1 + x2) / 2).toFixed(1)} ${(Math.min(y1, y2) - 42).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
      fill: "none",
      stroke: colorAt(i),
      "stroke-width": Math.max(2, Number(r.weight ?? 10) / 15),
    });
    attachMarkAttrs(arc, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), String(r.label ?? i), r.weight ?? 1);
    svg.appendChild(arc);
  });
  return svg;
}

export function renderHexbinMap(input: RenderInput): Element {
  const svg = createSvg(480, 380, input.title ?? "Hexbin / Grid Map");
  appendIndiaBackdrop(svg);
  const r = 20;
  input.rows.forEach((row, i) => {
    const [cx, cy] = projectIndia(Number(row.lon ?? 77), Number(row.lat ?? 20));
    const pts = Array.from({ length: 6 }, (_, k) => {
      const a = (Math.PI / 3) * k;
      return `${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`;
    }).join(" ");
    const hex = svgEl("polygon", { points: pts, fill: colorAt(0), opacity: 0.78, stroke: "#fff", "stroke-width": 1.6 });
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
