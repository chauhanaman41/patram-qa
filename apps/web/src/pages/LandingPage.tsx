import { useEffect, useState } from "react";
import demoTracesRaw from "../data/demoTraces.json";
import { PillNavbar } from "../components/PillNavbar";
import { StatusBadge } from "../components/StatusBadge";

interface Props {
  onNavigate: (path: string) => void;
}

interface DemoTrace {
  id: string;
  label: string;
  locale: string;
  question: string;
  source: string;
  answer: {
    status?: string;
    answer: string;
    localization_notice?: string;
    citations: { id: string; page: number; folio?: string | null; role: string; quote: string; box: number[]; static_page_img?: string; static_crop_img?: string }[];
  };
}

const TRACES = demoTracesRaw as DemoTrace[];

const SYNC_TOKENS = [
  { id: "entity", label: "Entity: Punjab" },
  { id: "period", label: "Period: FY2025" },
  { id: "value", label: "Value: 58" },
  { id: "unit", label: "Unit: INR crore" },
];

export function LandingPage({ onNavigate }: Props) {
  const [selectedTraceId, setSelectedTraceId] = useState<string>(TRACES[0].id);
  const [queryInput, setQueryInput] = useState<string>(TRACES[0].question);
  const [sandboxOpen, setSandboxOpen] = useState(false);
  const [syncKey, setSyncKey] = useState<string>("value");
  const [cropOpen, setCropOpen] = useState(true);
  const [parallax, setParallax] = useState<{ x: number; y: number }>({ x: 0, y: 0 });

  const activeTrace = TRACES.find((t) => t.id === selectedTraceId) ?? TRACES[0];

  useEffect(() => {
    const els = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
      els.forEach((el) => el.classList.add("in-view"));
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) entry.target.classList.add("in-view");
        });
      },
      { threshold: 0.12 },
    );
    els.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  const handleSandboxSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = queryInput.trim().toLowerCase();
    if (q.includes("gujarat") || q.includes("absent")) {
      setSelectedTraceId("absent-nearmiss");
    } else if (q.includes("badha") || q.includes("delta") || q.includes("2024")) {
      setSelectedTraceId("delta-hinglish");
    } else {
      setSelectedTraceId("lookup-en");
    }
    setSandboxOpen(true);
  };

  const chooseChip = (t: DemoTrace) => {
    setSelectedTraceId(t.id);
    setQueryInput(t.question);
    setSandboxOpen(true);
  };

  const hlClass = (key: string) => `tok-hl ${syncKey === key ? "active" : ""}`;

  return (
    <div className="landing">
      <PillNavbar onNavigate={onNavigate} />

      {/* 1. Hero Atmospheric Gradient + Interactive Visual Deck */}
      <section
        className="hero-band"
        onMouseMove={(e) => {
          const x = (e.clientX / window.innerWidth - 0.5) * 10;
          const y = (e.clientY / window.innerHeight - 0.5) * 8;
          setParallax({ x, y });
        }}
        onMouseLeave={() => setParallax({ x: 0, y: 0 })}
      >
        <div className="container hero-grid">
          <div>
            <div className="eyebrow">Evidence-Grounded Document QA</div>
            <h1 className="hero-h1">Ask English PDFs. Verify every claim down to the crop.</h1>
            <p className="hero-sub">
              Built around pinned BharatGen Patram 1.5 (local NF4 baseline) with native PyMuPDF geometry, 300 DPI table crops, normalized bounding-box citations, and a deterministic <code>&quot;not found&quot;</code> abstention gate.
            </p>
            <div className="hero-actions">
              <a href="/get-started" className="btn-accent" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
                Get Started →
              </a>
              <a href="/docs" className="hero-link" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
                Read Docs
              </a>
              <a href="/eval" className="hero-link" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>
                View Measured Runs
              </a>
            </div>
          </div>

          <div
            className="hero-deck"
            aria-label="Real artifact preview deck"
            style={{ transform: `translate3d(${parallax.x.toFixed(1)}px, ${parallax.y.toFixed(1)}px, 0)` }}
          >
            <div className="hero-visual-card">
              <div className="preview-head" style={{ marginBottom: 10 }}>
                <span className="mono">Annual_Report_Demo.pdf · p.3 (folio 1)</span>
                <StatusBadge status="verified" label="Real Local Artifact" />
              </div>
              <div className="hero-thumb-row">
                <div>
                  <img src="/assets/demo-page-3.png" alt="Rendered PDF page 3 of Annual Report Demo" className="hero-thumb-img" />
                  <div style={{ fontSize: "0.72rem", color: "#9ca3af", marginTop: 6 }}>120 DPI Whole-Page Overview</div>
                </div>
                <div>
                  <img src="/assets/demo-table-crop.png" alt="300 DPI table crop of Punjab revenue FY2025" className="hero-thumb-img" style={{ borderColor: "#f2551d" }} />
                  <div style={{ fontSize: "0.72rem", color: "#f2551d", marginTop: 6, fontWeight: 600 }}>300 DPI Padded Crop</div>
                </div>
              </div>
            </div>
            <div className="hero-visual-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
              <div>
                <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Deterministic Abstention Gate</div>
                <div className="mono" style={{ fontSize: "0.76rem", color: "#9ca3af" }}>{`{"answer":"not found","citations":[]}`}</div>
              </div>
              <StatusBadge status="not_found" label="not found" />
            </div>
          </div>
        </div>
      </section>

      {/* 2. Honest Capability Strip */}
      <section className="trust-strip" aria-label="Verified capabilities and scope">
        <div className="trust-items">
          <span>English PDFs (Native Geometry)</span>
          <span>Patram 1.5 NF4 Local</span>
          <span>300 DPI Crops</span>
          <span>92 Active Analytical Views</span>
          <span>FinQA Dev Retrieval Measured</span>
          <span>Indic Translation Pending Gate</span>
        </div>
      </section>

      {/* 3. Core Capabilities (Light) */}
      <section className="band-light" id="features">
        <div className="container">
          <h2 className="band-h2 reveal">Built so near-misses cannot masquerade as facts.</h2>
          <p className="band-lead reveal">
            Every design choice prevents silent context loss: wrong fiscal years, detached footnotes, misread table headers, and hallucinated answers on absent rows.
          </p>
          <div className="carousel-row">
            <article className="cap-card reveal">
              <span className="step-num">01</span>
              <h3>Canonical JSON Parsing</h3>
              <p>Stores reading order, normalized polygons, merged cell spans, units, and printed folios losslessly for computation and audit.</p>
            </article>
            <article className="cap-card reveal">
              <span className="step-num">02</span>
              <h3>Whole-Page + High-DPI Crops</h3>
              <p>120 DPI overview preserves document scope while 300 DPI padded crops verify dense tables, superscripts, and footnotes.</p>
            </article>
            <article className="cap-card reveal">
              <span className="step-num">03</span>
              <h3>Protected Slot Retrieval</h3>
              <p>Preserves exact codes, fiscal years, and units. Full Indic translation &amp; transliteration remain gated pending model access and human checks.</p>
            </article>
            <article className="cap-card reveal">
              <span className="step-num">04</span>
              <h3>Deterministic Abstention Gate</h3>
              <p>Hard entity, metric, and period checks run before output. Absent answers emit exact <code>{`{"answer":"not found","citations":[]}`}</code>.</p>
            </article>
          </div>
        </div>
      </section>

      {/* 4. Inline Client-Side Interactive Demo Sandbox */}
      <section className="band-subtle">
        <div className="container">
          <div className="query-showcase reveal">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
              <span style={{ fontSize: "0.78rem", fontWeight: 700, letterSpacing: "0.08em", textTransform: "uppercase", color: "#6b7280" }}>
                Interactive Pre-Recorded Demo Sandbox
              </span>
              <span className="mini-badge">No backend crash · Real local traces</span>
            </div>
            <form className="query-bar-landing" onSubmit={handleSandboxSubmit}>
              <input
                aria-label="Try a pre-recorded query"
                placeholder="Pick a preset below or press Ask →"
                value={queryInput}
                onChange={(e) => setQueryInput(e.target.value)}
              />
              <button type="submit" className="btn-accent" style={{ padding: "8px 16px" }}>Ask →</button>
            </form>
            <div className="prompt-chips">
              {TRACES.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  className={`prompt-chip ${selectedTraceId === t.id && sandboxOpen ? "active" : ""}`}
                  onClick={() => chooseChip(t)}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {sandboxOpen && (
              <div className="sandbox-result" role="region" aria-label="Pre-recorded query result">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 8 }}>
                  <StatusBadge
                    status={activeTrace.answer.answer === "not found" ? "not_found" : "verified"}
                    label={activeTrace.answer.answer === "not found" ? "not found" : "Pre-Recorded Verified Trace"}
                  />
                  <span style={{ fontSize: "0.74rem", color: "#6b7280" }}>{activeTrace.source}</span>
                </div>
                {activeTrace.answer.answer === "not found" ? (
                  <div className="mono" style={{ fontSize: "0.86rem", color: "#374151" }}>
                    {`{"answer":"not found","citations":[]}`}
                  </div>
                ) : (
                  <>
                    <div style={{ fontWeight: 600, fontSize: "1rem", marginBottom: 6 }}>{activeTrace.answer.answer}</div>
                    {activeTrace.answer.localization_notice && (
                      <div style={{ fontSize: "0.8rem", color: "#b45309", marginBottom: 6 }}>
                        {activeTrace.answer.localization_notice}
                      </div>
                    )}
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                      {activeTrace.answer.citations.map((c) => (
                        <button key={c.id} type="button" className="cite-pill" onClick={() => setCropOpen(true)}>
                          [p. {c.page}{c.folio ? ` · #${c.folio}` : ""}] ({c.role})
                        </button>
                      ))}
                    </div>
                  </>
                )}
                <div style={{ marginTop: 12, paddingTop: 10, borderTop: "1px solid #e5e7eb", fontSize: "0.84rem" }}>
                  Want to run this on your own PDFs?{" "}
                  <a href="/get-started" style={{ color: "#f2551d", fontWeight: 700, textDecoration: "none" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
                    Set up locally →
                  </a>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* 5A. Interactive 3-Projection Sync Tabs */}
      <section className="band-light" id="architecture">
        <div className="container">
          <h2 className="band-h2 reveal">Three projections. One canonical truth.</h2>
          <p className="band-lead reveal">
            Measured on 883 FinQA dev questions (9,177 supplied records, retrieval only): header-expanded rows improved complete top-5 retrieval from 270 to 347 hits (+8.72 pp, paired 95% CI [6.39, 11.18]).
          </p>
          <div className="proj-tabs" role="tablist" aria-label="Highlight linked field">
            {SYNC_TOKENS.map((tok) => (
              <button
                key={tok.id}
                type="button"
                role="tab"
                aria-selected={syncKey === tok.id}
                className={`proj-tab ${syncKey === tok.id ? "active" : ""}`}
                onClick={() => setSyncKey(tok.id)}
                onMouseEnter={() => setSyncKey(tok.id)}
              >
                {tok.label}
              </button>
            ))}
          </div>
          <div className="code-compare">
            <div className="code-box synced">
              <strong>Canonical JSON (Truth)</strong>
              <div>{`{`}</div>
              <div>{`  "header_path": [`}<span className={hlClass("period")} onClick={() => setSyncKey("period")}>&quot;FY2025&quot;</span>, <span className={hlClass("entity")} onClick={() => setSyncKey("entity")}>&quot;Punjab&quot;</span>{`],`}</div>
              <div>{`  "decimal": `}<span className={hlClass("value")} onClick={() => setSyncKey("value")}>&quot;58&quot;</span>{`,`}</div>
              <div>{`  "unit": `}<span className={hlClass("unit")} onClick={() => setSyncKey("unit")}>&quot;INR crore&quot;</span>{`,`}</div>
              <div>{`  "page": 3, "folio": "1"`}</div>
              <div>{`}`}</div>
            </div>
            <div className="code-box synced">
              <strong>Semantic HTML (Inspect)</strong>
              <div>{`<table>`}</div>
              <div>{`  <tr><th scope="col">`}<span className={hlClass("period")} onClick={() => setSyncKey("period")}>FY2025</span>{`</th></tr>`}</div>
              <div>{`  <tr><td>`}<span className={hlClass("entity")} onClick={() => setSyncKey("entity")}>Punjab</span>{`</td><td data-unit="`}<span className={hlClass("unit")} onClick={() => setSyncKey("unit")}>INR crore</span>{`">`}<span className={hlClass("value")} onClick={() => setSyncKey("value")}>58</span>{`</td></tr>`}</div>
              <div>{`</table>`}</div>
            </div>
            <div className="code-box synced">
              <strong>Header + Row (Search)</strong>
              <div>{`Annual Report | `}<span className={hlClass("period")} onClick={() => setSyncKey("period")}>FY2025</span></div>
              <div><span className={hlClass("entity")} onClick={() => setSyncKey("entity")}>Punjab</span>{` / Revenue: `}<span className={hlClass("value")} onClick={() => setSyncKey("value")}>58</span>{` (`}<span className={hlClass("unit")} onClick={() => setSyncKey("unit")}>INR crore</span>{`)`}</div>
              <div>{`Exclusions: returns`}</div>
            </div>
          </div>
        </div>
      </section>

      {/* 5B. Interactive Citation-to-Crop Demo */}
      <section className="band-dark">
        <div className="container split-2">
          <div className="reveal">
            <div className="eyebrow" style={{ color: "var(--color-accent)" }}>Table &amp; Citation Grounding</div>
            <h2 className="band-h2" style={{ color: "#fff" }}>Click any pill to jump to the exact 300 DPI crop.</h2>
            <p style={{ color: "#9ca3af", fontSize: "1.02rem" }}>
              High-DPI cropped views preserve merged column headers and footnotes. Toggle the real <code>Annual_Report_Demo.pdf</code> citation pill below to reveal the bbox overlay and zoomed crop.
            </p>
            <div style={{ marginTop: 18 }}>
              <button
                type="button"
                className={`cite-pill ${cropOpen ? "active" : ""}`}
                onClick={() => setCropOpen((v) => !v)}
              >
                [p. 3 · #1] {cropOpen ? "Hide BBox & Crop" : "Inspect BBox & Crop"}
              </button>
            </div>
          </div>
          <div className="crop-pair reveal">
            <div className="viewer-frame">
              <img src="/assets/demo-page-3.png" alt="Annual Report Demo PDF page 3" />
              {cropOpen && (
                <div
                  className="bbox-primary"
                  style={{ left: "11.76%", top: "15.15%", width: "56.86%", height: "8.84%" }}
                  title="value: Punjab 58"
                />
              )}
            </div>
            {cropOpen && (
              <div className="viewer-frame" style={{ borderColor: "#f2551d" }}>
                <img src="/assets/demo-table-crop.png" alt="Zoomed 300 DPI crop of Punjab 58" />
                <div style={{ padding: "8px 10px", background: "#181b21", color: "#e5e7eb", fontSize: "0.74rem" }} className="mono">
                  300 DPI Crop · FY2025 · Punjab 58
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* 5C. Cross-Lingual Pipeline SVG */}
      <section className="band-dark" style={{ borderTop: "1px solid rgba(255,255,255,0.08)" }}>
        <div className="container" style={{ textAlign: "center" }}>
          <div className="eyebrow" style={{ color: "var(--color-accent)" }}>Cross-Lingual Architecture</div>
          <h2 className="band-h2" style={{ color: "#fff" }}>Protect codes and units before pivoting.</h2>
          <p style={{ color: "#9ca3af", maxWidth: 640, margin: "0 auto 28px" }}>
            Glossary-protected slot masking and exact-match English fallback are active today. Neural IndicTrans2 translation and IndicXlit transliteration remain pending gated model access and fluent-speaker evaluation.
          </p>
          <img
            src="/assets/diagram-cross-lingual.svg"
            alt="Cross-lingual pipeline diagram: Indic query to protected pivot to English evidence gate to cited answer"
            style={{ width: "100%", maxWidth: 920, borderRadius: 18, display: "block", margin: "0 auto" }}
          />
        </div>
      </section>

      {/* 5D. Honest Abstention */}
      <section className="band-light">
        <div className="container split-2">
          <div className="reveal">
            <h2 className="band-h2">Honest abstention beats plausible fiction.</h2>
            <p style={{ color: "#4b5563", fontSize: "1.02rem" }}>
              When you mutate only the state, fiscal year, unit, or qualifier to an absent target, the hard gate refuses to substitute a neighbor row.
            </p>
          </div>
          <div style={{ display: "grid", gap: 12 }} className="reveal">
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
          <h2 className="band-h2 reveal">How it works</h2>
          <div className="steps-grid" style={{ marginTop: 28 }}>
            <div className="step-card reveal"><div className="step-num">01 INGEST</div><h3>Parse PDF</h3><p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Validate signatures, render canonical CropBox pages, and extract table/chart regions.</p></div>
            <div className="step-card reveal"><div className="step-num">02 INDEX</div><h3>Hybrid Search</h3><p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Store parent-child chunks, header-expanded rows, and exact identifier tokens under pinned snapshots.</p></div>
            <div className="step-card reveal"><div className="step-num">03 ASK</div><h3>Grounded QA</h3><p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Query with slot-protected codes, fiscal periods, and hard entity/metric gating.</p></div>
            <div className="step-card reveal"><div className="step-num">04 VERIFY</div><h3>Inspect Citations</h3><p style={{ color: "#4b5563", fontSize: "0.9rem" }}>Click inline <code>[p. X]</code> pills to inspect bounding boxes, 300 DPI crops, JSON traces, or 92 active views.</p></div>
          </div>
        </div>
      </section>

      {/* 7. Final CTA + Dark Footer */}
      <section className="band-dark" style={{ textAlign: "center" }}>
        <div className="container">
          <h2 className="band-h2" style={{ color: "#fff" }}>Ready to run Patram 1.5 locally?</h2>
          <p style={{ color: "#9ca3af", maxWidth: 540, margin: "0 auto 24px" }}>
            Follow the interactive 5-step setup guide to launch FastAPI on your machine and query your own PDFs with zero fabricated results.
          </p>
          <a href="/get-started" className="btn-accent" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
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
            <p style={{ fontSize: "0.84rem", margin: 0 }}>Local-first, evidence-grounded document intelligence built around BharatGen Patram 1.5.</p>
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
          </div>
          <div className="footer-col">
            <h4>Resources</h4>
            <a href="https://github.com/chauhanaman41/patram-qa" target="_blank" rel="noreferrer">GitHub Repo</a>
            <a href="https://huggingface.co/bharatgenai/Patram1.5-7B" target="_blank" rel="noreferrer">Patram 1.5 Model</a>
          </div>
          <div className="footer-col">
            <h4>Transparency</h4>
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Limitations &amp; Blockers</a>
            <a href="/eval" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Measured Artifacts</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
