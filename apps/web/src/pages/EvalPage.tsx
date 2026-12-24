import { useEffect, useState } from "react";
import staticEval from "../data/staticEval.json";
import { apiFetch, type RunsResponseDTO } from "../api/client";
import { BrandWordmark } from "../components/BrandWordmark";
import { StatusBadge } from "../components/StatusBadge";
import { ThemeToggle } from "../components/ThemeToggle";

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

const STATIC_SNAPSHOT = staticEval as unknown as RunsResponseDTO;

export function EvalPage({ theme, onToggleTheme, onNavigate }: Props) {
  const [data, setData] = useState<RunsResponseDTO>(STATIC_SNAPSHOT);
  const [mode, setMode] = useState<"static" | "live">("static");

  useEffect(() => {
    let cancelled = false;
    apiFetch<RunsResponseDTO>("/v1/runs")
      .then((live) => {
        if (!cancelled) {
          setData(live);
          setMode("live");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setData(STATIC_SNAPSHOT);
          setMode("static");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const ret = data?.measurements?.retrieval;
  const tr = data?.measurements?.training;

  return (
    <div className="docs-shell">
      <header className="wb-topbar">
        <div className="wb-topbar-group">
          <a href="/" className="pill-nav-brand" style={{ color: "var(--text)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
            <BrandWordmark height={22} />
          </a>
          <span className="mini-badge">Evaluation Audit</span>
        </div>
        <div className="wb-topbar-group">
          <a href="/get-started" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>Setup Guide</a>
          <a href="/app" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>Workbench</a>
          <a href="/docs" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Docs</a>
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      <main className="eval-wrap">
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", marginBottom: 8 }}>
          <h1 style={{ fontSize: "2rem", letterSpacing: "-0.025em", margin: 0 }}>Evaluation &amp; Slice Audit</h1>
          <StatusBadge
            status={mode === "live" ? "verified" : "warning"}
            label={mode === "live" ? "Live /v1/runs" : "Bundled Static Snapshot"}
          />
        </div>
        <p style={{ color: "var(--muted)", maxWidth: 760, margin: "0 0 20px" }}>
          {mode === "live"
            ? "Loaded live from your local FastAPI /v1/runs endpoint."
            : "Loaded from statically bundled real run artifacts captured locally (zero API required). Unmeasured benchmarks and human audits remain explicitly marked outstanding—no fabricated numbers."}
        </p>

        {ret && (
          <>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <h2 style={{ margin: 0 }}>{ret.dataset} ({ret.questions} questions · {ret.records} records)</h2>
              <StatusBadge status="verified" label="Measured Retrieval Only" />
            </div>
            <div className="metric-grid">
              <div className="metric-card">
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>Bare Row Recall@5</div>
                <div className="metric-val">{(ret.scores.row.complete_at_5 * 100).toFixed(2)}%</div>
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>{ret.scores.row.complete} / {ret.questions} complete</div>
              </div>
              <div className="metric-card">
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>Header + Row Recall@5</div>
                <div className="metric-val" style={{ color: "var(--color-accent)" }}>{(ret.scores.header_row.complete_at_5 * 100).toFixed(2)}%</div>
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>{ret.scores.header_row.complete} / {ret.questions} complete</div>
              </div>
              <div className="metric-card">
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>Paired Delta (Header − Row)</div>
                <div className="metric-val">+{(ret.header_vs_row.delta * 100).toFixed(2)} pp</div>
                <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>95% CI [{(ret.header_vs_row.ci_low * 100).toFixed(2)}, {(ret.header_vs_row.ci_high * 100).toFixed(2)}] · {ret.header_vs_row.families} families</div>
              </div>
            </div>

            <div className="metric-card">
              <h3 style={{ marginTop: 0 }}>Format Comparison (Supplied-Record Retrieval Only — Not QA Score)</h3>
              <table className="patram-companion-table">
                <thead>
                  <tr><th>Projection</th><th>Complete @5</th><th>Complete Rate</th><th>Page Hit @5</th></tr>
                </thead>
                <tbody>
                  {Object.entries(ret.scores).map(([k, s]) => (
                    <tr key={k}>
                      <td className="mono">{k}</td>
                      <td className="tabular">{s.complete} / {ret.questions}</td>
                      <td className="tabular">{(s.complete_at_5 * 100).toFixed(2)}%</td>
                      <td className="tabular">{(s.page_at_5 * 100).toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        <div className="metric-grid" style={{ marginTop: 20 }}>
          <div className="metric-card">
            <StatusBadge status="warning" label="Deferred" />
            <h3 style={{ margin: "10px 0 6px" }}>LoRA Training &amp; 6,000-Example Data</h3>
            <p style={{ fontSize: "0.88rem", color: "var(--muted)", margin: 0 }}>
              {tr
                ? `${tr.precision.toUpperCase()} smoke only (${tr.examples} generated examples, ${tr.steps} steps, peak ${(tr.peak_bytes / 1e9).toFixed(2)} GB). Deferred pending base-model error analysis.`
                : "No BF16 LoRA training run has been executed."}
            </p>
          </div>
          <div className="metric-card">
            <StatusBadge status="not_found" label="Outstanding" />
            <h3 style={{ margin: "10px 0 6px" }}>Held-Out FinQA Test, ChartQA &amp; Indic</h3>
            <p style={{ fontSize: "0.88rem", color: "var(--muted)", margin: 0 }}>
              FinQA test.json confirmation, ChartQA 200-item NF4 subset, scanned-table OCR tuning, and Indic translation/transliteration fluent-speaker checks remain open.
            </p>
          </div>
          <div className="metric-card">
            <StatusBadge status="warning" label="Known Failure" />
            <h3 style={{ margin: "10px 0 6px" }}>OCR Table Body &amp; Pie Chart Diagnosis</h3>
            <p style={{ fontSize: "0.88rem", color: "var(--muted)", margin: 0 }}>
              Tesseract dropped table body rows on both control pages (0/2). <code>budget-pie-2025-26.png</code> contains only <code>[पै. p.]</code> numeric labels and no category legend in the image.
            </p>
          </div>
        </div>

        {data && data.runs.length > 0 && (
          <div className="metric-card" style={{ marginTop: 20 }}>
            <h3 style={{ marginTop: 0 }}>Saved Run Artifacts (<code>var/runs/</code>)</h3>
            <table className="patram-companion-table">
              <thead><tr><th>Artifact</th><th>File</th></tr></thead>
              <tbody>
                {data.runs.map((r) => (
                  <tr key={r.id}>
                    <td className="mono">{r.id}</td>
                    <td className="mono">{r.filename}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
