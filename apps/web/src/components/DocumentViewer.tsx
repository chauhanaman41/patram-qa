import type { CitationDTO } from "../api/client";

interface Props {
  citation: CitationDTO | null;
  allCitations: CitationDTO[];
  onSelect: (c: CitationDTO) => void;
}

export function DocumentViewer({ citation, allCitations, onSelect }: Props) {
  const active = citation ?? allCitations[0] ?? null;
  if (!active) {
    return (
      <section className="panel" aria-label="Source document viewer">
        <h2>Source Inspector</h2>
        <p>No active citation selected.</p>
      </section>
    );
  }
  const pageCites = allCitations.filter((c) => c.version_id === active.version_id && c.page === active.page);
  const folioLabel = active.folio ? ` · printed ${active.folio}` : "";
  const imgUrl = `/v1/versions/${active.version_id}/pages/${active.page}`;

  return (
    <section className="panel" aria-label="Source document viewer">
      <h2>Source Inspector</h2>
      <p>
        <strong>{active.file}</strong> · PDF p. {active.page}
        {folioLabel}
      </p>
      <div className="viewer-stage">
        <img src={imgUrl} alt={`${active.file} PDF page ${active.page}`} />
        {pageCites.map((c) => {
          const [x0, y0, x1, y1] = c.box;
          const isQual = c.role === "footnote" || c.role === "exception" || c.role === "legend";
          return (
            <div
              key={c.id}
              className={isQual ? "overlay-qualifier" : "overlay-primary"}
              style={{
                left: `${x0 * 100}%`,
                top: `${y0 * 100}%`,
                width: `${Math.max(1, (x1 - x0) * 100)}%`,
                height: `${Math.max(1, (y1 - y0) * 100)}%`,
              }}
              aria-label={`${c.role}: ${c.quote}`}
            />
          );
        })}
      </div>
      <div style={{ marginTop: 12 }}>
        <strong>Highlighted quote ({active.role}):</strong> {active.quote}
      </div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
        {allCitations.map((c, idx) => (
          <button
            key={c.id}
            type="button"
            className="btn-secondary"
            aria-pressed={c.id === active.id}
            onClick={() => onSelect(c)}
          >
            [{idx + 1}] p.{c.page} ({c.role})
          </button>
        ))}
      </div>
    </section>
  );
}
