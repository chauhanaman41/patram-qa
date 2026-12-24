import { BrandWordmark } from "../components/BrandWordmark";
import { PillNavbar } from "../components/PillNavbar";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  onNavigate: (path: string) => void;
}

const FAILURES = [
  {
    num: "01",
    title: "Cross-Lingual Entity Drift",
    body: "Translating a question carelessly drops exact English tickers, fiscal years, or legal qualifiers before retrieval even begins.",
  },
  {
    num: "02",
    title: "Table Structure Collapse",
    body: "Naive text flatteners strip column headers, merged spans, and footnote markers, letting wrong rows match numeric queries.",
  },
  {
    num: "03",
    title: "Chart Blindness",
    body: "OCR alone misses axis scales, legends, and slice labels. Pairing overview pages with high-DPI crops keeps visual units auditable.",
  },
  {
    num: "04",
    title: "Near-Miss Hallucinations",
    body: "Standard RAG returns a neighboring year or state when an answer is missing. Hard slot verification forces literal \"not found\".",
  },
  {
    num: "05",
    title: "Whole-Page vs. Cropped Loss",
    body: "Shrinking a full page loses small digits and superscripts; cropping too tightly loses qualifying footnotes and headers.",
  },
  {
    num: "06",
    title: "Brittle Page Provenance",
    body: "PDF physical pages often differ from printed folio numbers. Citations store both alongside normalized bounding boxes.",
  },
];

const STACK = [
  { name: "BharatGen Patram 1.5", role: "Primary 7B VLM reader (pinned revision, local NF4 baseline)" },
  { name: "FastAPI + Python 3.11", role: "Local-first API bound to 127.0.0.1 with strict contracts" },
  { name: "PyMuPDF", role: "Canonical CropBox geometry, page rendering, and 300 DPI crops" },
  { name: "React 19 + TypeScript + Vite", role: "Static showcase, 92 active views, and 3-pane workbench" },
  { name: "Cloudflare Workers Assets", role: "Public edge hosting for the frontend showcase & bundled docs" },
  { name: "Hugging Face Hub", role: "Model distribution & pinned revision verification" },
  { name: "Codex & Antigravity", role: "Agentic engineering & verification workflows" },
  { name: "SQLite / PostgreSQL + S3", role: "Immutable content-addressed evidence storage & snapshot pinning" },
];

export function AboutPage({ onNavigate }: Props) {
  return (
    <div className="landing">
      <PillNavbar onNavigate={onNavigate} />

      <section className="hero-band" style={{ paddingBottom: 96 }}>
        <div className="container" style={{ maxWidth: 820, textAlign: "center" }}>
          <div className="eyebrow">About PATRAM QA</div>
          <h1 className="hero-h1" style={{ marginLeft: "auto", marginRight: "auto" }}>
            Why we built PATRAM QA
          </h1>
          <p className="hero-sub" style={{ marginLeft: "auto", marginRight: "auto" }}>
            Dense English PDFs hide critical qualifiers in footnotes, merged headers, and charts. We built a local-first evidence workspace designed so plausible near-misses cannot masquerade as verified facts.
          </p>
          <div className="hero-actions" style={{ justifyContent: "center" }}>
            <a href="/get-started" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
              <span className="pill-dot" /> Get Started
            </a>
            <a href="/eval" className="hero-link" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>
              Inspect Measured Artifacts
            </a>
          </div>
        </div>
      </section>

      <section className="band-light">
        <div className="container">
          <div className="section-center">
            <div className="eyebrow-dark">The Engineering Problem</div>
            <h2 className="band-h2">Six compounding failures we designed against</h2>
          </div>
          <div className="about-grid-3">
            {FAILURES.map((f) => (
              <article key={f.num} className="challenge-card-static">
                <span className="step-num">{f.num}</span>
                <h3>{f.title}</h3>
                <p>{f.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="band-subtle">
        <div className="container split-2">
          <div>
            <div className="eyebrow-dark">Local-First Philosophy</div>
            <h2 className="band-h2">Your PDFs stay on your machine.</h2>
            <p className="band-lead" style={{ marginBottom: 20 }}>
              The public Cloudflare deployment serves only the interactive showcase, setup guide, bundled repository documentation, and static run snapshots. All real document ingestion, indexing, and model inference run locally via FastAPI bound to <code>127.0.0.1:8000</code>.
            </p>
            <StatusBadge status="verified" label="Zero outbound document telemetry" />
          </div>
          <div className="about-quote-card">
            <div className="eyebrow-dark" style={{ marginBottom: 10 }}>Current Release Transparency</div>
            <p style={{ margin: "0 0 12px", color: "#374151", fontSize: "0.95rem" }}>
              Every open limitation is documented plainly in <code>/docs</code>:
            </p>
            <ul style={{ margin: 0, paddingLeft: 18, color: "#4b5563", fontSize: "0.9rem", display: "grid", gap: 6 }}>
              <li>Neural IndicTrans2 translation models are currently gated (HTTP 403 on HF) pending access approval.</li>
              <li>Tesseract dropped table body rows on both scanned control pages (0/2).</li>
              <li>FinQA dev retrieval is measured (+8.72 pp, 95% CI [6.39, 11.18]); held-out test confirmation and ChartQA remain open.</li>
              <li>Views 79–86 (geo &amp; placeholder maps) are intentionally disabled pending authoritative boundaries.</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="band-light">
        <div className="container">
          <div className="section-center">
            <div className="eyebrow-dark">Stack &amp; Credits</div>
            <h2 className="band-h2">Built with transparent open tooling</h2>
          </div>
          <div className="about-stack-grid">
            {STACK.map((item) => (
              <div key={item.name} className="stack-credit-card">
                <h3>{item.name}</h3>
                <p>{item.role}</p>
              </div>
            ))}
          </div>
          <div style={{ textAlign: "center", marginTop: 40, display: "flex", gap: 14, justifyContent: "center", flexWrap: "wrap" }}>
            <a href="https://github.com/chauhanaman41/patram-qa" target="_blank" rel="noreferrer" className="btn-pill-dark">
              <span className="pill-dot" /> View GitHub Repository
            </a>
            <a href="/get-started" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
              <span className="pill-dot" /> Local Setup Guide
            </a>
          </div>
        </div>
      </section>

      <footer className="footer-dark">
        <div className="footer-grid">
          <div>
            <div style={{ marginBottom: 12 }}>
              <BrandWordmark height={28} variant="light" />
            </div>
            <p style={{ fontSize: "0.84rem", margin: 0, maxWidth: 260 }}>
              Local-first, evidence-grounded document intelligence built around BharatGen Patram 1.5.
            </p>
            <div style={{ fontSize: "0.75rem", color: "#6b7280", marginTop: 14 }}>© 2026 PATRAM QA</div>
          </div>
          <div className="footer-col">
            <h4>Product</h4>
            <a href="/get-started" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>Setup Guide</a>
            <a href="/app" onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>Workbench</a>
            <a href="/eval" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Evaluation Audit</a>
          </div>
          <div className="footer-col">
            <h4>Documentation</h4>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Bundled Docs</a>
            <a href="/about" onClick={(e) => { e.preventDefault(); onNavigate("/about"); }}>About</a>
          </div>
          <div className="footer-col">
            <h4>Resources</h4>
            <a href="https://github.com/chauhanaman41/patram-qa" target="_blank" rel="noreferrer">GitHub Repo</a>
            <a href="https://huggingface.co/bharatgenai/Patram1.5-7B" target="_blank" rel="noreferrer">Patram 1.5 Model</a>
          </div>
          <div className="footer-col">
            <h4>System</h4>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Limitations</a>
            <a href="/eval" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Measured Artifacts</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
