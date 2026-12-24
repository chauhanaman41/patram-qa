export function sanitizeSvgExport(svg: SVGSVGElement): string {
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.querySelectorAll("script").forEach((s) => s.remove());
  return new XMLSerializer().serializeToString(clone);
}
