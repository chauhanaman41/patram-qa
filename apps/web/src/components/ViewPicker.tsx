import { useEffect, useRef, useState } from "react";
import { RENDERER_MAP, renderView } from "@patram/visuals";
import type { ViewDescriptorDTO } from "../api/client";

interface Props {
  activeViewId: number;
  descriptors: ViewDescriptorDTO[];
  rows: Record<string, unknown>[];
  onSwitchView: (viewId: number) => void;
}

export function ViewPicker({ activeViewId, rows, descriptors, onSwitchView }: Props) {
  const [search, setSearch] = useState("");
  const hostRef = useRef<HTMLDivElement | null>(null);
  const tableRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!hostRef.current || !tableRef.current || rows.length === 0) return;
    hostRef.current.innerHTML = "";
    tableRef.current.innerHTML = "";
    try {
      const out = renderView({ viewId: activeViewId, renderer: RENDERER_MAP[activeViewId].renderer, rows });
      hostRef.current.appendChild(out.container);
      tableRef.current.appendChild(out.companionTable);
    } catch (err) {
      hostRef.current.textContent = err instanceof Error ? err.message : "Unable to render view";
    }
  }, [activeViewId, rows]);

  const entries = Object.entries(RENDERER_MAP)
    .map(([id, meta]) => ({ id: Number(id), ...meta, spec: descriptors.find(d=>d.id===Number(id)) }))
    .filter((e) => e.id===activeViewId || `${e.id} ${e.name} ${e.renderer}`.toLowerCase().includes(search.toLowerCase()));

  return (
    <div style={{ marginTop: 16 }}>
      <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginBottom: 8 }}>
        <label htmlFor="view-search"><strong>View catalog (100 styles):</strong></label>
        <input
          id="view-search"
          type="search"
          placeholder="Search ID or style..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            padding: "5px 10px",
            border: "1px solid var(--border)",
            borderRadius: 8,
            background: "var(--bg)",
            color: "var(--text)",
            maxWidth: "100%",
          }}
        />
        <select
          aria-label="Choose visualization"
          value={activeViewId}
          onChange={(e) => onSwitchView(Number(e.target.value))}
          style={{
            padding: "5px 10px",
            border: "1px solid var(--border)",
            borderRadius: 8,
            background: "var(--bg)",
            color: "var(--text)",
            maxWidth: "100%",
            minWidth: 0,
          }}
        >
          {entries.map((e) => (
            <option key={e.id} value={e.id} disabled={!e.spec?.eligible}>
              #{e.id} · {e.name}{!e.spec?.eligible ? " — needs " + (e.spec?.missing_fields.join(", ") || "different data") : ""}
            </option>
          ))}
        </select>
      </div>
      <div ref={hostRef} className="panel" aria-label="Rendered visualization" />
      <details style={{ marginTop: 8 }}>
        <summary>Accessible companion data table</summary>
        <div ref={tableRef} />
      </details>
    </div>
  );
}
