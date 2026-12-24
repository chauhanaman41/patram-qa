import { useState } from "react";
import { PillNavbar } from "../components/PillNavbar";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  onNavigate: (path: string) => void;
}

export function LandingPage({ onNavigate }: Props) {
  const [previewQuery, setPreviewQuery] = useState("");
  const [previewLang, setPreviewLang] = useState("auto");

  const launchQuery = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (previewQuery.trim()) params.set("q", previewQuery.trim());
    if (previewLang !== "auto") params.set("lang", previewLang);
    const qs = params.toString();
    onNavigate(qs ? `/app?${qs}` : "/app");
  };

  return (
    <div className="landing">
      <PillNavbar onNavigate={onNavigate} />

      {/* 1. Hero Atmospheric Gradient */}
      <section className="hero-band">
        <div className="container hero-grid">
          <div>
            <div className="eyebrow">Multilingual Document Intelligence</div>
            <h1 className="hero-h1">Ask English PDFs in any Indian language. Verify every claim.</h1>
            <p className="hero-sub">
              Powered by pinned BharatGen Patram 1.5 with high-DPI table &amp; chart crops, normalized bounding-box citations, 100 analytical views, and a deterministic <code>&quot;not found&quot;</code> abstention gate.
            </p>
            <div className="hero-actions">
              <a href="/app" className="btn-accent" onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>
                Get Started →
              </a>
              <a href="/docs" className="hero-link" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
                Read Docs
              </a>
            </div>
          </div>

          <div className="preview-shell" aria-label="Workbench capability preview">
            <div className="preview-head">
              <span className="mono">patram-qa · /app</span>
              <StatusBadge status="verified" label="Pinned Evidence Mode" />
            </div>
            <div className="preview-card">
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.92rem" }}>Canonical Page Geometry</div>
                <div style={{ color: "#9ca3af", fontSize: "0.78rem" }}>Physical page vs printed folio · 0/90/180/270° CropBox</div>
              </div>
              <span className="type-tag">PDF</span>
            </div>
            <div className="preview-card">
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.92rem" }}>Header-Expanded Occupancy Grids</div>
                <div style={{ color: "#9ca3af", fontSize: "0.78rem" }}>300 DPI padded crops · subtotal exclusion</div>
              </div>
              <span className="type-tag">TABLE</span>
            </div>
            <div className="preview-card">
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.92rem" }}>Calibrated Axis Uncertainty</div>
                <div style={{ color: "#9ca3af", fontSize: "0.78rem" }}>Linear/log tick checks · legend &amp; footnote links</div>
              </div>
              <span className="type-tag">CHART</span>
            </div>
            <div className="preview-card" style={{ marginBottom: 0 }}>
              <div>
                <div style={{ fontWeight: 600, fontSize: "0.92rem" }}>Deterministic Abstention</div>
                <div style={{ color: "#9ca3af", fontSize: "0.78rem" }}>Absent claims serialize literally as <code>not found</code></div>
              </div>
              <StatusBadge status="not_found" label="not found" />
            </div>
          </div>
        </div>
      </section>

      {/* 2. Trust / Formats Strip */}
      <section className="trust-strip" aria-label="Supported languages and modalities">
        <div className="trust-items">
          <span>English PDFs</span>
          <span>हिन्दी Hindi</span>
          <span>తెలుగు Telugu</span>
          <span>தமிழ் Tamil</span>
          <span>বাংলা Bengali</span>
          <span>मराठी Marathi</span>
          <span>Tables &amp; Charts</span>
          <span>100 Analytical Views</span>
        </div>
      </section>

      {/* 3. Core Capabilities (Light) */}
      <section className="band-light" id="features">
        <div className="container">
          <h2 className="band-h2">Built so near-misses cannot masquerade as facts.</h2>
          <p className="band-lead">
            Every design choice prevents silent context loss: wrong fiscal years, detached footnotes, misread chart axes, and hallucinated answers on absent rows.
          </p>
          <div className="carousel-row">
            <article className="cap-card">
              <span className="step-num">01</span>
              <h3>Canonical JSON Parsing</h3>
              <p>Stores reading order, normalized polygons, merged cell spans, units, and printed folios losslessly for computation and audit.</p>
            </article>
            <article className="cap-card">
              <span className="step-num">02</span>
              <h3>Whole-Page + High-DPI Crops</h3>
              <p>120 DPI overview preserves document scope while 300 DPI padded crops verify dense tables, superscripts, and chart legends.</p>
            </article>
            <article className="cap-card">
              <span className="step-num">03</span>
              <h3>Cross-Lingual Pivot Retrieval</h3>
              <p>Protects codes, years, units, and negation across Hindi, Telugu, Tamil, Bengali, Marathi, Hinglish, Tanglish, and Tenglish.</p>
            </article>
            <article className="cap-card">
              <span className="step-num">04</span>
              <h3>Deterministic Abstention Gate</h3>
              <p>Hard slot checks precede statistical scoring. Absent answers emit exact <code>{`{"answer":"not found","citations":[]}`}</code>.</p>
            </article>
          </div>
        </div>
      </section>

      {/* 4. Interactive Query Preview (Light Subtle) */}
      <section className="band-subtle">
        <div className="container">
          <div className="query-showcase">
            <div style={{ fontSize: "0.78rem", fontWeight: 700, letterSpacing: "0.08em", textTransform: "uppercase", color: "#6b7280", marginBottom: 10 }}>
              Launch into the live workbench
            </div>
            <form className="query-bar-landing" onSubmit={launchQuery}>
              <input
                aria-label="Preview question"
                placeholder="Ask in Hindi, Telugu, Tamil, or English… @documents"
                value={previewQuery}
                onChange={(e) => setPreviewQuery(e.target.value)}
              />
              <select
                aria-label="Query language"
                value={previewLang}
                onChange={(e) => setPreviewLang(e.target.value)}
                style={{ border: "1px solid #e5e7eb", borderRadius: 9999, padding: "6px 12px", background: "#fff", color: "#111827", fontSize: "0.85rem" }}
              >
                <option value="auto">Auto</option>
                <option value="en">EN</option>
                <option value="hi">HI</option>
                <option value="te">TE</option>
                <option value="ta">TA</option>
                <option value="bn">BN</option>
                <option value="mr">MR</option>
              </select>
              <button type="submit" className="btn-accent" style={{ padding: "8px 16px" }}>Ask →</button>
            </form>
            <div style={{ fontSize: "0.78rem", color: "#6b7280", marginTop: 10 }}>
              Runs strictly against uploaded PDFs in your active collection—zero mock or fabricated answers.
            </div>
          </div>
        </div>
      </section>

      {/* 5A. Feature Deep-Dive — Light: Format Strategy */}
      <section className="band-light" id="architecture">
        <div className="container">
          <h2 className="band-h2">Three projections. One canonical truth.</h2>
          <p className="band-lead">
            Measured on 883 FinQA dev questions (9,177 supplied records): header-expanded rows improved complete top-5 retrieval from 270 to 347 hits (+8.72 pp, paired 95% CI [6.39, 11.18]).
          </p>
          <div className="code-compare">
            <div className="code-box">
              <strong>Canonical JSON (Truth)</strong>
              {`{\n  "cell_id": "c_03_02",\n  "header_path": ["FY2025", "Punjab"],\n  "decimal": "58",\n  "unit": "INR crore",\n  "page": 3, "folio": "1"\n}`}
            </div>
            <div className="code-box">
              <strong>Semantic HTML (Inspect)</strong>
              {`<table>\n  <tr><th scope="col">FY2025</th></tr>\n  <tr><td headers="h1">58</td></tr>\n</table>`}
            </div>
            <div className="code-box">
              <strong>Header + Row (Search)</strong>
              {`Annual Report | FY2025\nPunjab / Revenue: 58 (INR crore)\nExclusions: returns`}
            </div>
          </div>
        </div>
      </section>

      {/* 5B. Feature Deep-Dive — Dark: Table & Chart Retrieval */}
      <section className="band-dark">
        <div className="container split-2">
          <div>
            <div className="eyebrow" style={{ color: "var(--color-accent)" }}>Table &amp; Chart Grounding</div>
            <h2 className="band-h2" style={{ color: "#fff" }}>Every number keeps its header, unit, and footnote.</h2>
            <p style={{ color: "#9ca3af", fontSize: "1.02rem" }}>
              High-DPI cropped views preserve merged column spans, nested tables, and chart legends. Click any citation pill in the workbench to jump straight to the exact bounding box.
            </p>
            <div style={{ marginTop: 18 }}>
              <span className="cite-pill">[p. 3 · #1]</span>
              <span style={{ color: "#9ca3af", fontSize: "0.88rem", marginLeft: 8 }}>Opens PDF page 3 (printed folio 1) with live 300 DPI crop</span>
            </div>
          </div>
          <div className="code-box" style={{ fontSize: "0.82rem" }}>
            <strong>Verified Difference Trace</strong>
            {`{\n  "op": "difference",\n  "args": ["42", "58"],\n  "value": "16",\n  "unit": "INR crore",\n  "operands": ["PDF p.2 (FY2024)", "PDF p.3 (FY2025)"]\n}`}
          </div>
        </div>
      </section>

      {/* 5C. Feature Deep-Dive — Dark: Cross-Lingual Flow */}
      <section className="band-dark" style={{ borderTop: "1px solid rgba(255,255,255,0.08)" }}>
        <div className="container" style={{ textAlign: "center" }}>
          <div className="eyebrow" style={{ color: "var(--color-accent)" }}>Cross-Lingual Grounding</div>
          <h2 className="band-h2" style={{ color: "#fff" }}>Ask in your script. Ground in English evidence.</h2>
          <div className="flow-diagram" style={{ marginTop: 32 }}>
            <div className="flow-node">Indic / Code-Mixed Query</div>
            <span style={{ color: "#9ca3af" }}>→</span>
            <div className="flow-node">Protected Pivot + Exact Codes</div>
            <span style={{ color: "#9ca3af" }}>→</span>
            <div className="flow-node accent">English Evidence Gate</div>
            <span style={{ color: "#9ca3af" }}>→</span>
            <div className="flow-node">Cited Answer</div>
          </div>
        </div>
      </section>

      {/* 5D. Feature Deep-Dive — Light: Honest Abstention */}
      <section className="band-light">
        <div className="container split-2">
          <div>
            <h2 className="band-h2">Honest abstention beats plausible fiction.</h2>
            <p style={{ color: "#4b5563", fontSize: "1.02rem" }}>
              When you mutate only the state, fiscal year, unit, or qualifier to an absent target, the hard gate refuses to substitute a neighbor row. Abstentions are rendered neutrally—never disguised as crashes or fabricated figures.
            </p>
          </div>
          <div style={{ display: "grid", gap: 12 }}>
            <div style={{ border: "1px solid #e5e7eb", borderRadius: 14, padding: 16, background: "#f9fafb" }}>
              <StatusBadge status="verified" label="Supported Match" />
              <div style={{ marginTop: 8, fontWeight: 600 }}>Punjab Revenue FY2025: 58 INR crore</div>
              <div style={{ fontSize: "0.82rem", color: "#4b5563", marginTop: 4 }}>Footnotes attached: 1. Excludes returns</div>
            </div>
            <div style={{ border: "1px dashed #9ca3af", borderRadius: 14, padding: 16, background: "#f5f7fa" }}>
              <StatusBadge status="not_found" label="not found" />
              <div className="mono" style={{ marginTop: 8, fontSize: "0.86rem", color: "#374151" }}>
                {`{"answer":"not found","citations":[]}`}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6. How It Works */}
      <section className="band-subtle" id="how-it-works">
        <div className="container">
          <h2 className="band-h2">How it works</h2>
          <div className="steps-grid" style={{ marginTop: 28 }}>
            <div className="step-card">
              <div className="step-num">01 INGEST</div>
              <h3>Parse PDF</h3>
              <p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Validate signatures, render canonical CropBox pages, and extract high-DPI table/chart regions.</p>
            </div>
            <div className="step-card">
              <div className="step-num">02 INDEX</div>
              <h3>Hybrid Search</h3>
              <p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Store parent-child chunks, header-expanded rows, and exact identifier tokens under pinned snapshots.</p>
            </div>
            <div className="step-card">
              <div className="step-num">03 ASK</div>
              <h3>Cross-Lingual QA</h3>
              <p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Query in English, Indic scripts, or Hinglish/Tanglish/Tenglish with protected numbers and units.</p>
            </div>
            <div className="step-card">
              <div className="step-num">04 VERIFY</div>
              <h3>Inspect Citations</h3>
              <p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Click inline <code>[p. X]</code> pills to inspect bounding boxes, 300 DPI crops, JSON traces, or 100 views.</p>
            </div>
          </div>
        </div>
      </section>

      {/* 7. Security & Ownership */}
      <section className="band-light">
        <div className="container split-2">
          <div>
            <h2 className="band-h2">Your documents stay auditable.</h2>
            <p style={{ color: "#4b5563" }}>Local-first architecture keeps PDFs, prompts, and indexes inside your configured boundary with zero outbound telemetry.</p>
          </div>
          <div style={{ display: "grid", gap: 12 }}>
            <div className="cap-card"><strong>Citation Traceability</strong><p>Every supported claim resolves to immutable version ID, physical page, folio, and bbox coordinates.</p></div>
            <div className="cap-card"><strong>Exportable JSON / CSV / PDF</strong><p>Formula-sanitized CSVs, script-free SVGs, typed JSON bundles, and printable reports.</p></div>
            <div className="cap-card"><strong>Zero-Hallucination Policy</strong><p>All release limitations, unverified models, and pending human audits are published openly in <code>/docs</code>.</p></div>
          </div>
        </div>
      </section>

      {/* 8. Final CTA + Dark Footer */}
      <section className="band-dark" style={{ textAlign: "center" }}>
        <div className="container">
          <h2 className="band-h2" style={{ color: "#fff" }}>Ready to inspect real evidence?</h2>
          <p style={{ color: "#9ca3af", maxWidth: 540, margin: "0 auto 24px" }}>
            Open the 3-pane workbench to upload PDFs, ask grounded questions, and verify every citation live.
          </p>
          <a href="/app" className="btn-accent" onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>
            Get Started →
          </a>
        </div>
      </section>

      <footer className="footer-dark">
        <div className="footer-grid">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, color: "#f9fafb", fontWeight: 800, marginBottom: 10 }}>
              <span className="brand-mark">P</span> Patram 1.5
            </div>
            <p style={{ fontSize: "0.84rem", margin: 0 }}>Evidence-grounded multilingual document intelligence built around BharatGen Patram 1.5.</p>
          </div>
          <div className="footer-col">
            <h4>Product</h4>
            <a href="/app" onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>Workbench</a>
            <a href="/app/eval" onClick={(e) => { e.preventDefault(); onNavigate("/app/eval"); }}>Evaluation Audit</a>
          </div>
          <div className="footer-col">
            <h4>Documentation</h4>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Portal</a>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>API Reference</a>
          </div>
          <div className="footer-col">
            <h4>Resources</h4>
            <a href="https://github.com/chauhanaman41/patram-qa" target="_blank" rel="noreferrer">GitHub Repo</a>
            <a href="https://huggingface.co/bharatgenai/Patram1.5-7B" target="_blank" rel="noreferrer">Patram 1.5 Model</a>
          </div>
          <div className="footer-col">
            <h4>System</h4>
            <a href="/app/eval" onClick={(e) => { e.preventDefault(); onNavigate("/app/eval"); }}>Release Blockers</a>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Build Log</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
