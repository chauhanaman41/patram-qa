import { useEffect, useRef, useState } from "react";

interface Props {
  open: boolean;
  onClose: () => void;
  onUpload: (file: File, title: string, issuer: string) => Promise<void>;
}

const STAGES = ["Validating PDF", "Layout & Crops", "Indexing Chunks", "Ready"];

export function EvidenceModal({ open, onClose, onUpload }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [issuer, setIssuer] = useState("");
  const [stageIdx, setStageIdx] = useState(-1);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && open && stageIdx < 0) onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose, stageIdx]);

  if (!open) return null;

  const pickFile = (f: File | undefined) => {
    if (!f) return;
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.pdf$/i, ""));
    setError(null);
  };

  const submit = async () => {
    if (!file) return;
    setError(null);
    setStageIdx(0);
    const timer = window.setInterval(() => {
      setStageIdx((prev) => (prev < 2 ? prev + 1 : prev));
    }, 550);
    try {
      await onUpload(file, title || file.name.replace(/\.pdf$/i, ""), issuer);
      window.clearInterval(timer);
      setStageIdx(3);
      window.setTimeout(() => {
        setStageIdx(-1);
        setFile(null);
        setTitle("");
        setIssuer("");
        onClose();
      }, 350);
    } catch (err) {
      window.clearInterval(timer);
      setStageIdx(-1);
      setError(err instanceof Error ? err.message : "Upload failed");
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Add PDF document">
      <div className="modal-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
          <h2 style={{ margin: 0, fontSize: "1.2rem" }}>Add PDF Source</h2>
          <button type="button" className="btn-ghost" onClick={onClose} disabled={stageIdx >= 0 && stageIdx < 3}>
            Close
          </button>
        </div>

        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); pickFile(e.dataTransfer.files?.[0]); }}
          onClick={() => inputRef.current?.click()}
          style={{
            border: `2px dashed ${dragging ? "var(--color-accent)" : "var(--border)"}`,
            borderRadius: 12,
            padding: 24,
            textAlign: "center",
            cursor: "pointer",
            background: dragging ? "var(--color-accent-soft)" : "var(--bg)",
            marginBottom: 14,
          }}
        >
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf"
            style={{ display: "none" }}
            onChange={(e) => pickFile(e.target.files?.[0])}
          />
          {file ? (
            <div>
              <strong>{file.name}</strong>
              <div style={{ fontSize: "0.82rem", color: "var(--muted)" }}>{(file.size / 1024).toFixed(1)} KiB · PDF</div>
            </div>
          ) : (
            <div>
              <div style={{ fontWeight: 600 }}>Drop an English PDF here or click to browse</div>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)", marginTop: 4 }}>Max 250 MiB · Validated before parsing</div>
            </div>
          )}
        </div>

        <div style={{ display: "grid", gap: 10, marginBottom: 14 }}>
          <label style={{ fontSize: "0.84rem" }}>
            Title
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Annual Report FY2025"
              style={{ display: "block", width: "100%", marginTop: 4, padding: "8px 10px", borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg)" }}
            />
          </label>
          <label style={{ fontSize: "0.84rem" }}>
            Issuer (optional)
            <input
              value={issuer}
              onChange={(e) => setIssuer(e.target.value)}
              placeholder="State Finance Department"
              style={{ display: "block", width: "100%", marginTop: 4, padding: "8px 10px", borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg)" }}
            />
          </label>
        </div>

        {stageIdx >= 0 && (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 14 }} aria-live="polite">
            {STAGES.map((st, idx) => (
              <span
                key={st}
                className="mini-badge"
                style={{
                  borderColor: idx <= stageIdx ? "var(--color-accent)" : "var(--border)",
                  color: idx <= stageIdx ? "var(--color-accent)" : "var(--muted)",
                }}
              >
                {idx < stageIdx ? "✓ " : idx === stageIdx ? "● " : ""}{st}
              </span>
            ))}
          </div>
        )}

        {error && (
          <div style={{ color: "var(--status-error)", fontSize: "0.85rem", marginBottom: 12 }} role="alert">
            {error}
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
          <button type="button" className="btn-ghost" onClick={onClose} disabled={stageIdx >= 0 && stageIdx < 3}>Cancel</button>
          <button type="button" className="btn-accent" disabled={!file || stageIdx >= 0} onClick={submit}>
            {stageIdx >= 0 ? "Ingesting…" : "Ingest PDF"}
          </button>
        </div>
      </div>
    </div>
  );
}
