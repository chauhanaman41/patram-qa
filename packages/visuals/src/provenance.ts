import type { VisualRow } from "./types.js";

export function markToRowMap(rows: VisualRow[]): Map<string, VisualRow> {
  const map = new Map<string, VisualRow>();
  rows.forEach((r, i) => {
    map.set(`m${i + 1}`, r);
    if (r.row_id) map.set(String(r.row_id), r);
  });
  return map;
}
