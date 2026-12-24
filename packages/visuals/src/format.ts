export function formatNumber(v: unknown, unit?: string): string {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return String(v);
  const formatted = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 4 }).format(n);
  return unit ? `${formatted} ${unit}` : formatted;
}

export function truncateLabel(text: string, maxChars = 18): string {
  return text.length > maxChars ? `${text.slice(0, maxChars - 1)}…` : text;
}
