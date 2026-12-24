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
        if (!cancelled && (live.measurements || Object.keys(live.experiments ?? {}).length > 0)) {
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
  const { finqa, chart, scan_native: scan, scan_local: verified, xlit } = data.experiments ?? {};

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
            : "Bundled snapshot of local measurements. The benchmark results below measure different tasks."}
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
            <StatusBadge status={finqa ? "verified" : "warning"} label={finqa ? "Held-out retrieval" : "No saved score"} />
            <h3>FinQA test</h3>
            {finqa && <><p>Complete evidence in the first five hits rose from {finqa.scores.row.complete} to {finqa.scores.header_row.complete} of {finqa.questions} questions when row headers were included.</p>
              <p className="tabular">+{(100 * finqa.header_vs_row.delta).toFixed(2)} percentage points · 95% interval {(100 * finqa.header_vs_row.ci_low).toFixed(2)} to {(100 * finqa.header_vs_row.ci_high).toFixed(2)}</p>
              <small>This measures retrieval of supplied records. Answer generation was excluded.</small></>}
          </div>
          <div className="metric-card">
            <StatusBadge status={chart ? "verified" : "warning"} label={chart ? "NF4 reader subset" : "No completed run"} />
            <h3>ChartQA test sample</h3>
            {chart && <><p>{chart.scores.combined.correct} / {chart.scores.combined.total} correct using 5% numeric tolerance.</p>
              <p>Human questions {chart.scores.human.correct}/{chart.scores.human.total} · Machine questions {chart.scores.machine.correct}/{chart.scores.machine.total}</p>
              <small>Seed 42. Direct chart images, without PDF retrieval. This sample does not establish a full benchmark score.</small></>}
          </div>
          <div className="metric-card">
            <h3>Indic language checks</h3>
            <p>{xlit ? <>IndicXlit greedy decoding matched {xlit.exact} of {xlit.total} hand-selected spellings across five scripts.</> : "No saved transliteration result."}</p>
            <small>IndicTrans2 access and independent fluent-speaker review remain outstanding.</small>
          </div>
          <div className="metric-card">
            <h3>Image-only table checks</h3>
            {scan ? <><p>Whole-page OCR found all expected body tokens on {scan.baseline}/{scan.pages} generated scans. Cell crops bound the expected rows on {scan.bound}/{scan.pages}.</p>
            <p>OCR pipeline {scan.passed}/{scan.total} checks. {verified && <>Patram NF4 verification {verified.passed}/{verified.total} checks.</>}</p></> : <p>No completed scan check.</p>}
            <small>These fixtures contain one ruled grid per page. A separate budget pie image has paise labels but no visible category legend.</small>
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
