import type { VisualRow } from "./types.js";

export function buildCompanionTable(rows: VisualRow[], caption: string): HTMLTableElement {
  const table = document.createElement("table");
  table.className = "patram-companion-table";
  table.setAttribute("aria-label", `${caption} data table`);
  const cap = document.createElement("caption");
  cap.textContent = caption;
  table.appendChild(cap);

  if (rows.length === 0) return table;
  const cols = Object.keys(rows[0]).filter((k) => k !== "scores" && k !== "dest_lat" && k !== "dest_lon");
  const thead = document.createElement("thead");
  const trHead = document.createElement("tr");
  for (const col of cols) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = col;
    trHead.appendChild(th);
  }
  thead.appendChild(trHead);
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  rows.forEach((r, idx) => {
    const tr = document.createElement("tr");
    const rid = String(r.row_id ?? `r${idx + 1}`);
    tr.setAttribute("data-row-id", rid);
    tr.setAttribute("data-mark-id", `m${idx + 1}`);
    for (const col of cols) {
      const td = document.createElement("td");
      const v = r[col];
      td.textContent = v === null || v === undefined ? "unknown" : String(v);
      tr.appendChild(td);
    }
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  return table;
}
