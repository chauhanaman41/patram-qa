import { useState } from "react";
import type { CitationDTO } from "../api/client";

type InspectorTab = "page" | "crop" | "json";

interface Props {
  citation: CitationDTO | null;
  allCitations: CitationDTO[];
  onSelect: (c: CitationDTO) => void;
}

export function DocumentViewer({ citation, allCitations, onSelect }: Props) {
  const [tab, setTab] = useState<InspectorTab>("page");
  const [zoom, setZoom] = useState(1);
  const [cropMode, setCropMode] = useState<"image" | "structured">("image");
  const [copied, setCopied] = useState(false);

  const active = citation ?? allCitations[0] ?? null;

  if (!active) {
    return (
      <section className="wb-pane wb-right" aria-label="Evidence Inspector">
        <div className="wb-pane-head">
          <strong style={{ fontSize: "0.9rem" }}>Evidence Inspector</strong>
        </div>
        <div className="wb-scroll" style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
          <p>Click any inline <span className="cite-pill">[p. X]</span> citation pill in the thread to inspect the rendered PDF page, high-DPI crop, bounding-box overlay, and canonical JSON trace.</p>
        </div>
      </section>
    );
  }

  const pageCites = allCitations.filter((c) => c.version_id === active.version_id && c.page === active.page);
  const imgUrl = active.static_page_img ?? `/v1/versions/${active.version_id}/pages/${active.page}`;
  const [x0, y0, x1, y1] = active.box;
  const cropUrl =
    active.static_crop_img ??
    `/v1/versions/${active.version_id}/pages/${active.page}/crop?x0=${x0.toFixed(4)}&y0=${y0.toFixed(4)}&x1=${x1.toFixed(4)}&y1=${y1.toFixed(4)}&dpi=300`;
  const jsonTrace = JSON.stringify(active, null, 2);

  const copyJson = async () => {
    try {
      await navigator.clipboard.writeText(jsonTrace);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1200);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section className="wb-pane wb-right" aria-label="Evidence Inspector">
      <div className="wb-pane-head">
        <div style={{ minWidth: 0 }}>
          <div style={{ fontWeight: 600, fontSize: "0.88rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {active.file}
          </div>
          <div style={{ fontSize: "0.75rem", color: "var(--muted)" }} className="mono">
            PDF p. {active.page}{active.folio ? ` · printed ${active.folio}` : ""} · {active.role}
          </div>
        </div>
        <div style={{ display: "flex", gap: 4 }}>
          <button type="button" className="btn-ghost" style={{ padding: "3px 8px", fontSize: "0.78rem" }} onClick={() => setZoom((z) => Math.max(0.75, +(z - 0.25).toFixed(2)))} aria-label="Zoom out">−</button>
          <span className="mini-badge tabular">{Math.round(zoom * 100)}%</span>
          <button type="button" className="btn-ghost" style={{ padding: "3px 8px", fontSize: "0.78rem" }} onClick={() => setZoom((z) => Math.min(2.5, +(z + 0.25).toFixed(2)))} aria-label="Zoom in">+</button>
        </div>
      </div>

      <div className="insp-tabs" role="tablist" aria-label="Inspector views">
        <button type="button" role="tab" aria-selected={tab === "page"} className={tab === "page" ? "active" : ""} onClick={() => setTab("page")}>PDF Page</button>
        <button type="button" role="tab" aria-selected={tab === "crop"} className={tab === "crop" ? "active" : ""} onClick={() => setTab("crop")}>Crop / Table</button>
        <button type="button" role="tab" aria-selected={tab === "json"} className={tab === "json" ? "active" : ""} onClick={() => setTab("json")}>JSON / Trace</button>
      </div>

      <div className="wb-scroll">
        {tab === "page" && (
          <div style={{ overflow: "auto" }}>
            <div className="viewer-frame" style={{ width: `${zoom * 100}%` }}>
              <img src={imgUrl} alt={`${active.file} PDF page ${active.page}`} />
              {pageCites.map((c) => {
                const [bx0, by0, bx1, by1] = c.box;
                const isQual = c.role === "footnote" || c.role === "exception" || c.role === "legend";
                return (
                  <div
                    key={c.id}
                    className={isQual ? "bbox-qualifier" : "bbox-primary"}
                    style={{
                      left: `${bx0 * 100}%`,
                      top: `${by0 * 100}%`,
                      width: `${Math.max(1.5, (bx1 - bx0) * 100)}%`,
                      height: `${Math.max(1.5, (by1 - by0) * 100)}%`,
                    }}
                    title={`${c.role}: ${c.quote}`}
                  />
                );
              })}
            </div>
            <div style={{ marginTop: 12, fontSize: "0.84rem" }}>
              <strong style={{ color: "var(--color-accent)" }}>{active.role}:</strong> {active.quote}
            </div>
          </div>
        )}

        {tab === "crop" && (
          <div>
            <div style={{ display: "flex", gap: 6, marginBottom: 10 }}>
              <button type="button" className={cropMode === "image" ? "btn-accent" : "btn-ghost"} style={{ padding: "4px 12px", fontSize: "0.8rem" }} onClick={() => setCropMode("image")}>
                Image View (300 DPI)
              </button>
              <button type="button" className={cropMode === "structured" ? "btn-accent" : "btn-ghost"} style={{ padding: "4px 12px", fontSize: "0.8rem" }} onClick={() => setCropMode("structured")}>
                Structured View
              </button>
            </div>
            {cropMode === "image" ? (
              <div className="viewer-frame">
                <img src={cropUrl} alt={`High-DPI crop of ${active.file} page ${active.page}`} />
              </div>
            ) : (
              <table className="patram-companion-table">
                <thead>
                  <tr><th>Field</th><th>Value</th></tr>
                </thead>
                <tbody>
                  <tr><td>Document</td><td>{active.file}</td></tr>
                  <tr><td>PDF Page</td><td className="tabular">{active.page}</td></tr>
                  <tr><td>Printed Folio</td><td>{active.folio ?? "—"}</td></tr>
                  <tr><td>Role</td><td>{active.role}</td></tr>
                  <tr><td>Quote</td><td>{active.quote}</td></tr>
                  <tr><td>BBox [x0,y0,x1,y1]</td><td className="mono">{active.box.map((n) => n.toFixed(3)).join(", ")}</td></tr>
                </tbody>
              </table>
            )}
          </div>
        )}

        {tab === "json" && (
          <div>
            <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 8 }}>
              <button type="button" className="btn-ghost" style={{ padding: "4px 10px", fontSize: "0.78rem" }} onClick={copyJson}>
                {copied ? "✓ Copied" : "Copy JSON"}
              </button>
            </div>
            <pre className="json-view">{jsonTrace}</pre>
          </div>
        )}

        {allCitations.length > 1 && (
          <div style={{ marginTop: 16, paddingTop: 12, borderTop: "1px solid var(--border)" }}>
            <div style={{ fontSize: "0.75rem", color: "var(--muted)", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.06em" }}>
              All Citations ({allCitations.length})
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {allCitations.map((c, idx) => (
                <button
                  key={c.id}
                  type="button"
                  className={`cite-pill ${c.id === active.id ? "active" : ""}`}
                  onClick={() => onSelect(c)}
                >
                  [{idx + 1}] p.{c.page} ({c.role})
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
