import { useEffect, useState } from "react";
import { apiFetch, type RunsResponseDTO } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { ThemeToggle } from "../components/ThemeToggle";

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

export function EvalPage({ theme, onToggleTheme, onNavigate }: Props) {
  const [data, setData] = useState<RunsResponseDTO | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<RunsResponseDTO>("/v1/runs")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load evaluation runs"));
  }, []);

  const ret = data?.measurements?.retrieval;
  const tr = data?.measurements?.training;

  return (
    <div className="docs-shell">
      <header className="wb-topbar">
        <div className="wb-topbar-group">
          <a href="/" className="pill-nav-brand" style={{ color: "var(--text)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
            <span className="brand-mark">P</span>
            <span>Patram 1.5</span>
          </a>
          <span className="mini-badge">Evaluation Audit</span>
        </div>
        <div className="wb-topbar-group">
          <a href="/app" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>Workbench</a>
          <a href="/docs" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Docs</a>
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      <main className="eval-wrap">
        <h1 style={{ fontSize: "2rem", letterSpacing: "-0.025em", margin: "0 0 8px" }}>Evaluation &amp; Slice Audit</h1>
        <p style={{ color: "var(--muted)", maxWidth: 740, margin: "0 0 20px" }}>
          Displays only real saved artifacts served from <code>/v1/runs</code>. Unmeasured benchmarks and human audits are explicitly marked outstanding—no fabricated numbers.
        </p>

        {error && (
          <div className="metric-card">
            <StatusBadge status="error" label="API Unavailable" />
            <p style={{ color: "var(--muted)", marginTop: 8 }}>{error}</p>
          </div>
        )}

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
              <h3 style={{ marginTop: 0 }}>Format Comparison (Supplied-Record Retrieval Only)</h3>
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
            <StatusBadge status="warning" label={tr?.status ?? "No Training Run"} />
            <h3 style={{ margin: "10px 0 6px" }}>LoRA Adapter Status</h3>
            <p style={{ fontSize: "0.88rem", color: "var(--muted)", margin: 0 }}>
              {tr
                ? `${tr.precision.toUpperCase()} smoke only (${tr.examples} generated examples, ${tr.steps} steps, peak ${(tr.peak_bytes / 1e9).toFixed(2)} GB). No blind promotion.`
                : "No BF16 LoRA training run has been executed."}
            </p>
          </div>
          <div className="metric-card">
            <StatusBadge status="not_found" label="Outstanding" />
            <h3 style={{ margin: "10px 0 6px" }}>Blind Multilingual Panel &amp; Official QA</h3>
            <p style={{ fontSize: "0.88rem", color: "var(--muted)", margin: 0 }}>
              Official FinQA/DocVQA/MP-DocVQA/ChartQA QA scores, 300+/300+ calibration audit, and 3,240-query blind panel remain unmeasured.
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
