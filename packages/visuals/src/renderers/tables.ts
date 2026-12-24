import { attachMarkAttrs, colorAt, createSvg, linearScale, svgEl } from "../scales.js";
import type { RenderInput } from "../types.js";

function makeStyledTable(cls: string, caption: string): HTMLTableElement {
  const t = document.createElement("table");
  t.className = `patram-table ${cls}`;
  const cap = document.createElement("caption");
  cap.textContent = caption;
  t.appendChild(cap);
  return t;
}

export function renderSummaryTable(input: RenderInput): Element {
  const t = makeStyledTable("v-001-summary", input.title ?? "Summary Table");
  const rows = input.rows;
  if (!rows.length) return t;
  const cols = Object.keys(rows[0]);
  const thead = document.createElement("thead");
  const htr = document.createElement("tr");
  cols.forEach((c) => {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = c;
    htr.appendChild(th);
  });
  thead.appendChild(htr);
  t.appendChild(thead);
  const tbody = document.createElement("tbody");
  rows.forEach((r, idx) => {
    const tr = document.createElement("tr");
    cols.forEach((c) => {
      const td = document.createElement("td");
      const val = r[c];
      td.textContent = val === null || val === undefined || val === "" ? "unknown" : String(val);
      if (typeof val === "number") td.style.fontVariantNumeric = "tabular-nums";
      attachMarkAttrs(td, `m${idx + 1}-${c}`, String(r.row_id ?? `r${idx + 1}`), c, val);
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderPivotTable(input: RenderInput): Element {
  const rowKeys = [...new Set(input.rows.map((r) => String(r.dept ?? r.entity ?? r.label ?? "Row")))];
  const colKeys = [...new Set(input.rows.map((r) => String(r.q ?? r.period ?? r.series ?? "Col")))];
  const mat = new Map<string, number>();
  let grand = 0;
  for (const r of input.rows) {
    if (r.is_subtotal) continue;
    const rk = String(r.dept ?? r.entity ?? r.label ?? "Row");
    const ck = String(r.q ?? r.period ?? r.series ?? "Col");
    const v = Number(r.value ?? 0);
    if (!Number.isFinite(v)) continue;
    mat.set(`${rk}|${ck}`, (mat.get(`${rk}|${ck}`) ?? 0) + v);
    grand += v;
  }
  const t = makeStyledTable("v-002-pivot", input.title ?? "Pivot Table");
  const thead = document.createElement("thead");
  const htr = document.createElement("tr");
  ["Group", ...colKeys, "Total"].forEach((c) => {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = c;
    htr.appendChild(th);
  });
  thead.appendChild(htr);
  t.appendChild(thead);
  const tbody = document.createElement("tbody");
  rowKeys.forEach((rk, ri) => {
    const tr = document.createElement("tr");
    const rh = document.createElement("th");
    rh.scope = "row";
    rh.textContent = rk;
    tr.appendChild(rh);
    let rtot = 0;
    colKeys.forEach((ck) => {
      const v = mat.get(`${rk}|${ck}`) ?? 0;
      rtot += v;
      const td = document.createElement("td");
      td.textContent = String(v);
      attachMarkAttrs(td, `m${ri}-${ck}`, rk, `${rk} · ${ck}`, v);
      tr.appendChild(td);
    });
    const totTd = document.createElement("td");
    totTd.textContent = String(rtot);
    totTd.style.fontWeight = "700";
    attachMarkAttrs(totTd, `m-rtot-${ri}`, rk, `${rk} Total`, rtot);
    tr.appendChild(totTd);
    tbody.appendChild(tr);
  });
  const foot = document.createElement("tfoot");
  const ftr = document.createElement("tr");
  const fh = document.createElement("th");
  fh.textContent = "Grand Total";
  ftr.appendChild(fh);
  colKeys.forEach((ck) => {
    const csum = rowKeys.reduce((s, rk) => s + (mat.get(`${rk}|${ck}`) ?? 0), 0);
    const td = document.createElement("td");
    td.textContent = String(csum);
    ftr.appendChild(td);
  });
  const gtd = document.createElement("td");
  gtd.textContent = String(grand);
  gtd.setAttribute("data-grand-total", String(grand));
  attachMarkAttrs(gtd, "m-grand-total", "grand", "Grand Total", grand);
  ftr.appendChild(gtd);
  foot.appendChild(ftr);
  t.appendChild(tbody);
  t.appendChild(foot);
  return t;
}

export function renderComparisonMatrix(input: RenderInput): Element {
  const t = makeStyledTable("v-003-comparison-matrix", input.title ?? "Comparison Matrix");
  const tbody = document.createElement("tbody");
  input.rows.forEach((r, i) => {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = String(r.label ?? r.entity ?? `Option ${i + 1}`);
    tr.appendChild(th);
    const td = document.createElement("td");
    const v = r.value;
    td.textContent = v === null || v === undefined ? "unknown" : v === true ? "Yes ✓" : v === false ? "No ✕" : String(v);
    attachMarkAttrs(td, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), th.textContent, v ?? "unknown");
    tr.appendChild(td);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderHeatmapTable(input: RenderInput): Element {
  const vals = input.rows.map((r) => Number(r.value)).filter(Number.isFinite);
  const lo = Math.min(0, ...vals);
  const hi = Math.max(1, ...vals);
  const alpha = linearScale(lo, hi, 0.12, 0.85);
  const t = makeStyledTable("v-004-heatmap-table", input.title ?? "Heatmap Table (global scale)");
  const tbody = document.createElement("tbody");
  input.rows.forEach((r, i) => {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.textContent = String(r.label ?? r.entity ?? `Row ${i + 1}`);
    tr.appendChild(th);
    const td = document.createElement("td");
    const v = r.value;
    if (v === null || v === undefined || !Number.isFinite(Number(v))) {
      td.textContent = "missing";
      td.style.backgroundImage = "repeating-linear-gradient(45deg,#e5e7eb,#e5e7eb 4px,#fff 4px,#fff 8px)";
    } else {
      const n = Number(v);
      td.textContent = String(n);
      td.style.backgroundColor = n < 0 ? `rgba(213,94,0,${alpha(n)})` : `rgba(0,114,178,${alpha(n)})`;
      td.style.color = alpha(n) > 0.55 ? "#fff" : "#111827";
      td.setAttribute("data-heat-alpha", alpha(n).toFixed(3));
    }
    attachMarkAttrs(td, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), th.textContent, v);
    tr.appendChild(td);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderSparklineTable(input: RenderInput): Element {
  const wrap = document.createElement("div");
  wrap.className = "v-005-sparkline-table";
  const byEnt = new Map<string, number[]>();
  input.rows.forEach((r) => {
    const ent = String(r.entity ?? r.label ?? "Series");
    const v = Number(r.value);
    if (Number.isFinite(v)) {
      byEnt.set(ent, [...(byEnt.get(ent) ?? []), v]);
    }
  });
  const allVals = [...byEnt.values()].flat();
  const lo = Math.min(...allVals, 0);
  const hi = Math.max(...allVals, 1);
  const sx = (i: number, n: number) => 6 + (n > 1 ? (i / (n - 1)) * 108 : 54);
  const sy = linearScale(lo, hi, 24, 4);
  const t = makeStyledTable("sparkline-inner", input.title ?? "Sparkline Table");
  const tbody = document.createElement("tbody");
  let idx = 0;
  for (const [ent, vals] of byEnt.entries()) {
    idx += 1;
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.textContent = ent;
    tr.appendChild(th);
    const td = document.createElement("td");
    const svg = createSvg(120, 28, `${ent} sparkline`);
    const pts = vals.map((v, i) => `${sx(i, vals.length)},${sy(v)}`).join(" ");
    svg.appendChild(svgEl("polyline", { points: pts, fill: "none", stroke: colorAt(idx - 1), "stroke-width": 2 }));
    const last = vals[vals.length - 1];
    svg.appendChild(svgEl("circle", { cx: sx(vals.length - 1, vals.length), cy: sy(last), r: 3, fill: colorAt(idx - 1) }));
    attachMarkAttrs(svg, `m${idx}`, ent, ent, last);
    td.appendChild(svg);
    const valTd = document.createElement("td");
    valTd.textContent = String(last);
    tr.appendChild(td);
    tr.appendChild(valTd);
    tbody.appendChild(tr);
  }
  t.appendChild(tbody);
  wrap.appendChild(t);
  return wrap;
}

export function renderRaciTable(input: RenderInput): Element {
  const tasks = [...new Set(input.rows.map((r) => String(r.task ?? r.label ?? "Task")))];
  const actors = [...new Set(input.rows.map((r) => String(r.actor ?? r.entity ?? "Actor")))];
  const t = makeStyledTable("v-006-raci", input.title ?? "RACI Matrix");
  const thead = document.createElement("thead");
  const htr = document.createElement("tr");
  ["Task", ...actors, "Accountable Check"].forEach((c) => {
    const th = document.createElement("th");
    th.textContent = c;
    htr.appendChild(th);
  });
  thead.appendChild(htr);
  t.appendChild(thead);
  const tbody = document.createElement("tbody");
  tasks.forEach((task, ti) => {
    const tr = document.createElement("tr");
    const th = document.createElement("th");
    th.textContent = task;
    tr.appendChild(th);
    let aCount = 0;
    actors.forEach((actor) => {
      const hit = input.rows.find((r) => String(r.task ?? r.label) === task && String(r.actor ?? r.entity) === actor);
      const role = hit ? String(hit.role ?? "").toUpperCase() : "—";
      if (role === "A") aCount += 1;
      const td = document.createElement("td");
      td.textContent = role;
      td.setAttribute("data-raci-role", role);
      attachMarkAttrs(td, `m${ti}-${actor}`, task, `${task} · ${actor}`, role);
      tr.appendChild(td);
    });
    const chk = document.createElement("td");
    chk.textContent = aCount === 1 ? "OK" : aCount === 0 ? "Missing A" : `Conflict (${aCount} A)`;
    tr.appendChild(chk);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderDecisionMatrix(input: RenderInput): Element {
  const weights = (input.parameters?.weights ?? {}) as Record<string, number>;
  const t = makeStyledTable("v-007-decision-matrix", input.title ?? "Decision Matrix (Weighted Scoring)");
  const crits = Object.keys(weights);
  const thead = document.createElement("thead");
  const htr = document.createElement("tr");
  ["Option", ...crits.map((c) => `${c} (w=${weights[c]})`), "Weighted Total"].forEach((h) => {
    const th = document.createElement("th");
    th.textContent = h;
    htr.appendChild(th);
  });
  thead.appendChild(htr);
  t.appendChild(thead);
  const tbody = document.createElement("tbody");
  input.rows.forEach((r, i) => {
    const tr = document.createElement("tr");
    const opt = String(r.option ?? r.entity ?? r.label ?? `Opt ${i + 1}`);
    const th = document.createElement("th");
    th.textContent = opt;
    tr.appendChild(th);
    const scores = (r.scores ?? {}) as Record<string, number>;
    let tot = 0;
    crits.forEach((c) => {
      const s = Number(scores[c] ?? 0);
      const contrib = s * Number(weights[c] ?? 0);
      tot += contrib;
      const td = document.createElement("td");
      td.textContent = `${s} → ${contrib.toFixed(2)}`;
      tr.appendChild(td);
    });
    const totTd = document.createElement("td");
    totTd.textContent = String(Number(tot.toFixed(4)));
    totTd.setAttribute("data-weighted-total", totTd.textContent);
    attachMarkAttrs(totTd, `m${i + 1}`, String(r.row_id ?? opt), `${opt} total`, tot);
    tr.appendChild(totTd);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderCrossTabTable(input: RenderInput): Element {
  const t = makeStyledTable("v-008-crosstab", input.title ?? "Cross-Tabulation");
  const tbody = document.createElement("tbody");
  let total = 0;
  input.rows.forEach((r, i) => {
    const cnt = Number(r.count ?? r.value ?? 1);
    total += cnt;
    const tr = document.createElement("tr");
    const td1 = document.createElement("td");
    td1.textContent = String(r.label ?? r.entity ?? `Cell ${i + 1}`);
    const td2 = document.createElement("td");
    td2.textContent = String(cnt);
    attachMarkAttrs(td2, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), td1.textContent, cnt);
    tr.appendChild(td1);
    tr.appendChild(td2);
    tbody.appendChild(tr);
  });
  const trTot = document.createElement("tr");
  trTot.innerHTML = `<th>Total</th><td data-crosstab-total="${total}">${total}</td>`;
  tbody.appendChild(trTot);
  t.appendChild(tbody);
  return t;
}

export function renderRedlineTable(input: RenderInput): Element {
  const t = makeStyledTable("v-009-redline", input.title ?? "Diff / Redline Table");
  const thead = document.createElement("thead");
  thead.innerHTML = "<tr><th>Clause</th><th>Change</th><th>Previous</th><th>Revised</th></tr>";
  t.appendChild(thead);
  const tbody = document.createElement("tbody");
  input.rows.forEach((r, i) => {
    const tr = document.createElement("tr");
    const chg = String(r.change ?? "edited");
    tr.setAttribute("data-change", chg);
    const vals = [String(r.id ?? r.row_id ?? `cl-${i + 1}`), chg, String(r.old_text ?? ""), String(r.new_text ?? r.text ?? "")];
    vals.forEach((v, ci) => {
      const td = document.createElement("td");
      td.textContent = v;
      if (ci === 1) td.style.fontWeight = "700";
      if (ci === 2 && chg === "edited") td.style.textDecoration = "line-through";
      if (ci === 3 && chg === "edited") td.style.color = "#0072B2";
      tr.appendChild(td);
    });
    attachMarkAttrs(tr, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), vals[0], chg);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}

export function renderGlossaryTable(input: RenderInput): Element {
  const t = makeStyledTable("v-010-glossary", input.title ?? "Glossary / Entity Index");
  const sorted = [...input.rows].sort((a, b) => String(a.label ?? a.entity ?? "").localeCompare(String(b.label ?? b.entity ?? "")));
  const tbody = document.createElement("tbody");
  sorted.forEach((r, i) => {
    const tr = document.createElement("tr");
    const dt = document.createElement("th");
    dt.textContent = String(r.entity ?? r.label ?? `Term ${i + 1}`);
    const dd = document.createElement("td");
    dd.textContent = String(r.text ?? r.definition ?? "Mention only (no definition)");
    attachMarkAttrs(tr, `m${i + 1}`, String(r.row_id ?? `r${i + 1}`), dt.textContent, dd.textContent);
    tr.appendChild(dt);
    tr.appendChild(dd);
    tbody.appendChild(tr);
  });
  t.appendChild(tbody);
  return t;
}
