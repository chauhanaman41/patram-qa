import type { VisualRow } from "./types.js";

export const CATEGORICAL_PALETTE = [
  "#0072B2",
  "#D55E00",
  "#009E73",
  "#6A51A3",
  "#8C510A",
  "#374151",
] as const;

export function colorAt(index: number): string {
  return CATEGORICAL_PALETTE[Math.abs(index) % CATEGORICAL_PALETTE.length];
}

export function numericVals(rows: VisualRow[], key = "value"): number[] {
  const out: number[] = [];
  for (const r of rows) {
    const v = Number(r[key]);
    if (r[key] !== null && r[key] !== undefined && Number.isFinite(v)) {
      out.push(v);
    }
  }
  return out;
}

export function quantileType7(values: number[], p: number): number {
  const s = [...values].sort((a, b) => a - b);
  if (s.length === 0) return 0;
  if (s.length === 1) return s[0];
  const h = (s.length - 1) * p;
  const lo = Math.floor(h);
  const hi = Math.ceil(h);
  return lo === hi ? s[lo] : s[lo] + (h - lo) * (s[hi] - s[lo]);
}

export function sampleStd(values: number[]): number {
  if (values.length < 2) return 0;
  const m = values.reduce((a, b) => a + b, 0) / values.length;
  const v = values.reduce((a, x) => a + (x - m) ** 2, 0) / (values.length - 1);
  return Math.sqrt(v);
}

export function linearScale(domainMin: number, domainMax: number, rangeMin: number, rangeMax: number): (v: number) => number {
  const span = domainMax - domainMin;
  if (Math.abs(span) < 1e-12) return () => (rangeMin + rangeMax) / 2;
  return (v: number) => rangeMin + ((v - domainMin) / span) * (rangeMax - rangeMin);
}

export function createSvg(width = 640, height = 340, label = "Chart"): SVGSVGElement {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("width", String(width));
  svg.setAttribute("height", String(height));
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", label);
  svg.setAttribute("class", "patram-svg-chart");
  svg.style.maxWidth = "100%";
  svg.style.height = "auto";
  svg.style.fontFamily = "'Noto Sans', system-ui, sans-serif";
  return svg;
}

export function svgEl<K extends keyof SVGElementTagNameMap>(
  tag: K,
  attrs: Record<string, string | number>,
  text?: string,
): SVGElementTagNameMap[K] {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  if (text !== undefined) el.textContent = text;
  return el;
}

export function attachMarkAttrs(el: Element, markId: string, rowId: string, label: string, val: unknown): void {
  el.setAttribute("data-mark-id", markId);
  el.setAttribute("data-row-id", rowId);
  el.setAttribute("data-label", label);
  if (val !== undefined && val !== null) el.setAttribute("data-value", String(val));
  el.setAttribute("tabindex", "0");
  el.setAttribute("role", "graphics-symbol");
  el.setAttribute("aria-label", `${label}: ${val ?? "missing"}`);
}
