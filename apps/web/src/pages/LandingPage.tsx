import { useEffect, useRef, useState } from "react";
import demoTracesRaw from "../data/demoTraces.json";
import { BrandWordmark } from "../components/BrandWordmark";
import { ParticleField } from "../components/ParticleField";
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
    citations: { id: string; page: number; folio?: string | null; role: string; quote: string; box: number[] }[];
  };
}

const TRACES = demoTracesRaw as DemoTrace[];

const KB_CARDS = [
  { img: "/assets/thumb-annual-report.svg", title: "Annual Report FY25", tag: "PDF" },
  { img: "/assets/thumb-table-grid.svg", title: "Revenue Breakdown", tag: "TABLE" },
  { img: "/assets/thumb-chart-trend.svg", title: "Trend & Axis Scale", tag: "CHART" },
  { img: "/assets/thumb-paper-cols.svg", title: "Research Paper Layout", tag: "PDF" },
  { img: "/assets/thumb-indic-brief.svg", title: "Indic Pivot Status", tag: "INDIC" },
  { img: "/assets/thumb-footnote-crop.svg", title: "Footnote Provenance", tag: "CROP" },
];

const DEV_STACK = [
  "Codex", "Antigravity", "Hugging Face", "BharatGen Patram 1.5",
  "FastAPI", "PyMuPDF", "React 19", "TypeScript", "Cloudflare Workers", "Python 3.11", "Vite",
];

const CHALLENGES = [
  { num: "01", title: "Cross-Lingual Entity Drift", body: "Preserving exact English tickers, fiscal years, and legal terms when planning Indic or code-mixed queries." },
  { num: "02", title: "Table Structure Collapse", body: "Stopping Markdown flatteners from destroying merged headers, rowspan/colspan, and qualifying footnotes." },
  { num: "03", title: "Chart Blindness", body: "Pairing VLM transcription with 300 DPI cropped chart images so axis scales and legends stay auditable." },
  { num: "04", title: "Near-Miss Hallucinations", body: "Blocking plausible-sounding wrong-year or wrong-state answers with a deterministic \"not found\" abstention gate." },
  { num: "05", title: "Whole-Page vs. Cropped Loss", body: "Combining 120 DPI whole-page layout geometry with 300 DPI padded crops so neither scope nor fine print is lost." },
  { num: "06", title: "Brittle Page Provenance", body: "Mapping every claim to both physical PDF page index and printed folio number with clickable bounding boxes." },
];

const COVERFLOW = [
  { img: "/assets/thumb-table-grid.svg", label: "Financial Tables", desc: "Header-expanded occupancy grids keeping units and footnotes linked." },
  { img: "/assets/thumb-annual-report.svg", label: "Policy PDFs", desc: "Immutable content-addressed snapshots with version retirement." },
  { img: "/assets/thumb-chart-trend.svg", label: "Chart Crops", desc: "300 DPI padded crops with linear/log tick uncertainty checks." },
  { img: "/assets/thumb-paper-cols.svg", label: "Research Papers", desc: "Two-column reading order preserving spanning tables & captions." },
];

const GRAPH_NODES = [
  { id: "n1", title: "Annual Report p. 3", sub: "Folio 1 · FY2025", style: { top: "10%", left: "6%" }, path: "M 230 180 C 170 140, 150 96, 120 74" },
  { id: "n2", title: "Table Crop (300 DPI)", sub: "Punjab 58 INR Cr", style: { top: "10%", right: "6%" }, path: "M 230 180 C 290 140, 310 96, 340 74" },
  { id: "n3", title: "Footnote 1", sub: "Excludes returns", style: { bottom: "10%", left: "6%" }, path: "M 230 180 C 170 220, 150 264, 120 286" },
  { id: "n4", title: "Hinglish Delta Query", sub: "FY24→FY25 (+16)", style: { bottom: "10%", right: "6%" }, path: "M 230 180 C 290 220, 310 264, 340 286" },
];

const ROW_1 = ["PDFs", "TABLES", "CHARTS", "FOOTNOTES", "ANNUAL REPORTS", "POLICY DOCS"];
const ROW_2 = ["HINDI (PLANNED)", "TELUGU (GATED)", "TAMIL (GATED)", "BENGALI (GATED)", "MARATHI (GATED)", "HINGLISH PIVOT"];
const ROW_3 = ["300 DPI CROPS", "JSON TRACES", "CITATIONS", "ABSTENTION", "SNAPSHOT PINNING", "92 ACTIVE VIEWS"];

const MODES = ["Patram 1.5 Local", "Hybrid + Rerank", "Strict Abstention", "Table/Chart Vision", "Slot-Protected Pivot"];

export function LandingPage({ onNavigate }: Props) {
  const [heroScroll, setHeroScroll] = useState(0);
  const [selectedTraceId, setSelectedTraceId] = useState(TRACES[0].id);
  const [queryInput, setQueryInput] = useState(TRACES[0].question);
  const [sandboxOpen, setSandboxOpen] = useState(false);
  const [modeOpen, setModeOpen] = useState(false);
  const [activeMode, setActiveMode] = useState(MODES[0]);
  const [cfIdx, setCfIdx] = useState(0);
  const [extracted, setExtracted] = useState(false);
  const [litNode, setLitNode] = useState<string | null>(null);
  const [graphDrawn, setGraphDrawn] = useState(false);
  const [cardsConverged, setCardsConverged] = useState(false);
  const [challengeIdx, setChallengeIdx] = useState(0);

  const carouselRef = useRef<HTMLDivElement | null>(null);
  const convergeRef = useRef<HTMLDivElement | null>(null);
  const graphRef = useRef<HTMLDivElement | null>(null);

  const activeTrace = TRACES.find((t) => t.id === selectedTraceId) ?? TRACES[0];

  useEffect(() => {
    const onScroll = () => setHeroScroll(Math.min(1, window.scrollY / 600));
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const reveals = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
      reveals.forEach((el) => el.classList.add("in-view"));
      setGraphDrawn(true);
      setCardsConverged(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            if (entry.target === graphRef.current) setGraphDrawn(true);
            if (entry.target === convergeRef.current) setCardsConverged(true);
          }
        });
      },
      { threshold: 0.14 },
    );
    reveals.forEach((el) => io.observe(el));
    if (graphRef.current) io.observe(graphRef.current);
    if (convergeRef.current) io.observe(convergeRef.current);
    return () => io.disconnect();
  }, []);

  const scrollChallenges = (dir: number) => {
    const next = (challengeIdx + dir + CHALLENGES.length) % CHALLENGES.length;
    setChallengeIdx(next);
    if (carouselRef.current) {
      carouselRef.current.scrollTo({ left: next * 356, behavior: "smooth" });
    }
  };

  const handleSandboxSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = queryInput.trim().toLowerCase();
    if (q.includes("gujarat") || q.includes("absent")) setSelectedTraceId("absent-nearmiss");
    else if (q.includes("badha") || q.includes("delta") || q.includes("2024")) setSelectedTraceId("delta-hinglish");
    else setSelectedTraceId("lookup-en");
    setSandboxOpen(true);
  };

  const cfPrev = () => setCfIdx((i) => (i - 1 + COVERFLOW.length) % COVERFLOW.length);
  const cfNext = () => setCfIdx((i) => (i + 1) % COVERFLOW.length);
  const leftCf = (cfIdx - 1 + COVERFLOW.length) % COVERFLOW.length;
  const rightCf = (cfIdx + 1) % COVERFLOW.length;

  return (
    <div className="landing">
      {/* Section 1: Floating Pill Navbar */}
      <PillNavbar onNavigate={onNavigate} />

      {/* Section 2: Hero Section */}
      <section className="hero-band">
        <div className="container hero-grid">
          <div>
            <div className="eyebrow">Evidence-Grounded Document Intelligence</div>
            <h1 className="hero-h1">Your documents are your edge.</h1>
            <p className="hero-sub">
              Verify every number, table, and chart across English PDFs down to the 300 DPI crop—with deterministic <code>&quot;not found&quot;</code> abstention and local-first ownership.
            </p>
            <div className="hero-actions">
              <a href="/get-started" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
                <span className="pill-dot" /> Get Started
              </a>
              <span className="hero-note">100% Local &amp; Free</span>
            </div>
          </div>

          <div
            className="kb-window"
            style={{ transform: `scale(${(1 - heroScroll * 0.04).toFixed(3)}) translateY(${(heroScroll * -12).toFixed(1)}px)` }}
            aria-label="Your Patram Knowledge Base preview"
          >
            <div className="kb-topbar">
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <div className="kb-dots"><span /><span /><span /></div>
                <span className="kb-title">Your Patram Knowledge Base</span>
              </div>
              <a
                href="/get-started"
                className="btn-accent"
                style={{ padding: "4px 10px", fontSize: "0.68rem" }}
                onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}
              >
                + ADD PDF
              </a>
            </div>
            <div className="kb-grid">
              {KB_CARDS.map((card, i) => (
                <div
                  key={card.title}
                  className="kb-card"
                  style={{
                    animationDelay: `${i * 60}ms`,
                    transform: i < 2 ? `translateY(${(heroScroll * -10).toFixed(1)}px)` : undefined,
                  }}
                >
                  <img src={card.img} alt={card.title} loading="eager" />
                  <div className="kb-card-meta">
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{card.title}</span>
                    <span className="kb-card-tag">{card.tag}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Section 3: Trusted Development Stack Marquee */}
      <section className="marquee-band" aria-label="Built and verified with">
        <div className="eyebrow-dark" style={{ textAlign: "center", marginBottom: 18 }}>Built &amp; Verified With</div>
        <div className="marquee-viewport">
          <div className="marquee-track">
            {[...DEV_STACK, ...DEV_STACK].map((name, i) => (
              <span key={`${name}-${i}`} className="marquee-logo">{name}</span>
            ))}
          </div>
        </div>
      </section>

      {/* Section 4: Challenge Cards Carousel */}
      <section className="band-light" id="features">
        <div className="container">
          <div className="section-center reveal">
            <h2 className="band-h2">Why engineers make PATRAM QA part of their day</h2>
            <div className="stat-pills-row">
              <span className="stat-pill-item"><span className="pill-dot" /> 300 DPI Table Crops</span>
              <span className="stat-pill-item"><span className="pill-dot" /> Slot-Protected Indic Planning</span>
              <span className="stat-pill-item"><span className="pill-dot" /> Zero-Hallucination Gate</span>
            </div>
          </div>
          <div ref={carouselRef} className="carousel-scroller" role="region" aria-label="Core document QA challenges">
            {CHALLENGES.map((ch) => (
              <article key={ch.num} className="challenge-card">
                <div>
                  <span className="step-num">{ch.num}</span>
                  <h3>{ch.title}</h3>
                  <p>{ch.body}</p>
                </div>
                <span className="eyebrow-dark" style={{ margin: 0, fontSize: 10 }}>Challenge Addressed</span>
              </article>
            ))}
          </div>
          <div className="carousel-controls">
            <button type="button" className="circle-arrow" onClick={() => scrollChallenges(-1)} aria-label="Previous challenge">←</button>
            <div style={{ display: "flex", gap: 6 }}>
              {CHALLENGES.map((c, i) => (
                <button key={c.num} type="button" className={`pager-dot ${challengeIdx === i ? "active" : ""}`} onClick={() => scrollChallenges(i - challengeIdx)} aria-label={`Go to challenge ${i + 1}`} />
              ))}
            </div>
            <button type="button" className="circle-arrow" onClick={() => scrollChallenges(1)} aria-label="Next challenge">→</button>
          </div>
        </div>
      </section>

      {/* Section 5: Converging Cards + Interactive @documents Chat Bar */}
      <section className="band-light" style={{ paddingTop: 24 }}>
        <div className="rounded-band" ref={convergeRef}>
          <div className="section-center" style={{ marginBottom: 16 }}>
            <div className="eyebrow-dark">Your Local Knowledge Base</div>
            <h2 className="band-h2">One living space for your documents and the Patram AI you choose</h2>
            <div style={{ marginTop: 18 }}>
              <a href="/docs" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
                <span className="pill-dot" /> Discover
              </a>
            </div>
          </div>

          <div className={`converge-row ${cardsConverged ? "stacked" : "fanned"}`} aria-hidden="true">
            {KB_CARDS.map((card, i) => (
              <div key={card.title} className="converge-card" style={{ transform: `rotate(${(i - 2.5) * 4}deg)` }}>
                <img src={card.img} alt="" />
              </div>
            ))}
          </div>
          <div style={{ textAlign: "center", fontSize: "0.78rem", color: "#6b7280", marginBottom: 16, fontWeight: 500 }}>
            6 source types from your local PDFs · Mode: <strong style={{ color: "#111827" }}>{activeMode}</strong>
          </div>

          <form className="chat-pill-bar" onSubmit={handleSandboxSubmit}>
            <input
              aria-label="Ask a pre-recorded query"
              placeholder="Ask in Hinglish or English… and your"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
            />
            <span className="at-chip">@documents</span>
            <button type="button" className="circle-arrow" style={{ width: 32, height: 32 }} onClick={() => setModeOpen((v) => !v)} aria-label="Choose query mode">▾</button>
            <button type="submit" className="send-black" aria-label="Run pre-recorded demo">↑</button>
            {modeOpen && (
              <div className="mode-menu" role="menu">
                {MODES.map((m) => (
                  <button key={m} type="button" role="menuitem" className={activeMode === m ? "active" : ""} onClick={() => { setActiveMode(m); setModeOpen(false); }}>
                    {m}
                  </button>
                ))}
              </div>
            )}
          </form>

          <div className="prompt-chips">
            {TRACES.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`prompt-chip ${selectedTraceId === t.id && sandboxOpen ? "active" : ""}`}
                onClick={() => { setSelectedTraceId(t.id); setQueryInput(t.question); setSandboxOpen(true); }}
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
                <span style={{ fontSize: "0.72rem", color: "#6b7280" }}>{activeTrace.source}</span>
              </div>
              {activeTrace.answer.answer === "not found" ? (
                <div className="mono" style={{ fontSize: "0.84rem", color: "#374151" }}>{`{"answer":"not found","citations":[]}`}</div>
              ) : (
                <>
                  <div style={{ fontWeight: 600, marginBottom: 6 }}>{activeTrace.answer.answer}</div>
                  {activeTrace.answer.localization_notice && (
                    <div style={{ fontSize: "0.78rem", color: "#b45309", marginBottom: 6 }}>{activeTrace.answer.localization_notice}</div>
                  )}
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {activeTrace.answer.citations.map((c) => (
                      <span key={c.id} className="cite-pill">[p. {c.page}{c.folio ? ` · #${c.folio}` : ""}] ({c.role})</span>
                    ))}
                  </div>
                </>
              )}
              <div style={{ marginTop: 10, paddingTop: 10, borderTop: "1px solid #e5e7eb", fontSize: "0.82rem" }}>
                Want to run this on your own PDFs?{" "}
                <a href="/get-started" style={{ color: "#f2551d", fontWeight: 600, textDecoration: "none" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
                  Set up locally →
                </a>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Section 6: Particle Transition Statement */}
      <section className="particle-band">
        <ParticleField />
        <div className="container reveal">
          <h2 className="statement-h2" style={{ color: "#111827" }}>Parse any PDF in one click</h2>
          <h2 className="statement-h2" style={{ color: "#1D3557" }}>We&apos;ll verify every claim.</h2>
          <p style={{ position: "relative", zIndex: 2, fontSize: "0.9rem", color: "#6b7280", margin: "14px 0 0", fontWeight: 500 }}>
            Parsed. Indexed. Grounded.
          </p>
          <div className="rising-cards">
            {[
              { img: "/assets/demo-page-3.png", label: "PDF Page (120 DPI)" },
              { img: "/assets/demo-table-crop.png", label: "Financial Crop (300 DPI)" },
              { img: "/assets/thumb-chart-trend.svg", label: "Calibrated Axis" },
              { img: "/assets/thumb-footnote-crop.svg", label: "Canonical JSON Trace" },
            ].map((item, idx) => (
              <div key={item.label} className="rising-card" style={{ transform: `translateY(${(idx % 2 === 0 ? -8 : 8)}px)` }}>
                <img src={item.img} alt={item.label} />
                <span>{item.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 7: Effortlessly Organized (3-Card Coverflow Carousel) */}
      <section className="band-light" style={{ paddingTop: 12 }}>
        <div className="rounded-band split-2">
          <div className="reveal">
            <div className="eyebrow-dark">Organization</div>
            <h2 className="band-h2">Effortlessly organized</h2>
            <p className="band-lead" style={{ marginBottom: 22 }}>
              PATRAM QA automatically separates prose, multi-level tables, charts, and footnotes into canonical JSON structures without losing provenance.
            </p>
            <a href="/docs" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
          <div>
            <div className="coverflow-stage">
              <div className="cf-card side" onClick={cfPrev}>
                <img src={COVERFLOW[leftCf].img} alt={COVERFLOW[leftCf].label} />
                <div className="cf-card-lbl">{COVERFLOW[leftCf].label}</div>
              </div>
              <div className="cf-card center">
                <img src={COVERFLOW[cfIdx].img} alt={COVERFLOW[cfIdx].label} />
                <div className="cf-card-lbl">{COVERFLOW[cfIdx].label}</div>
              </div>
              <div className="cf-card side" onClick={cfNext}>
                <img src={COVERFLOW[rightCf].img} alt={COVERFLOW[rightCf].label} />
                <div className="cf-card-lbl">{COVERFLOW[rightCf].label}</div>
              </div>
            </div>
            <p style={{ textAlign: "center", fontSize: "0.84rem", color: "#4b5563", margin: "12px 0 8px" }}>{COVERFLOW[cfIdx].desc}</p>
            <div className="carousel-controls">
              <button type="button" className="circle-arrow" onClick={cfPrev} aria-label="Previous category">←</button>
              <div style={{ display: "flex", gap: 6 }}>
                {COVERFLOW.map((c, i) => (
                  <button key={c.label} type="button" className={`pager-dot ${cfIdx === i ? "active" : ""}`} onClick={() => setCfIdx(i)} aria-label={c.label} />
                ))}
              </div>
              <button type="button" className="circle-arrow" onClick={cfNext} aria-label="Next category">→</button>
            </div>
          </div>
        </div>
      </section>

      {/* Section 8: Dark Feature Band A — Summarize & Extract */}
      <section className="band-dark">
        <div className="container split-2">
          <div className="reveal">
            <div className="eyebrow-accent">Summarize &amp; Extract</div>
            <h2 className="band-h2" style={{ color: "#ffffff" }}>Verify hours of reading in seconds</h2>
            <p className="band-lead">
              Extract structured values, units, and qualifying footnotes directly from dense PDF tables—then jump straight to the exact crop.
            </p>
            <a href="/docs" className="btn-pill-dark" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
          <div className={`extract-card ${extracted ? "extracted" : ""}`}>
            {!extracted ? (
              <div>
                <div style={{ position: "relative", borderRadius: 12, overflow: "hidden", marginBottom: 14 }}>
                  <img src="/assets/demo-page-3.png" alt="Annual Report Demo PDF page 3" style={{ width: "100%", maxHeight: 240, objectFit: "cover", objectPosition: "top", display: "block", background: "#fff" }} />
                  <button
                    type="button"
                    className="btn-accent"
                    style={{ position: "absolute", right: 14, bottom: 14 }}
                    onClick={() => setExtracted(true)}
                  >
                    EXTRACT
                  </button>
                </div>
                <div style={{ fontSize: "0.82rem", color: "#9ca3af" }}>
                  Click <strong style={{ color: "#f9fafb" }}>EXTRACT</strong> to morph into the verified structured trace from <code>Annual_Report_Demo.pdf</code>.
                </div>
              </div>
            ) : (
              <div style={{ animation: "fadeSlideIn 260ms ease-out" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <StatusBadge status="verified" label="Verified Summary" />
                  <button type="button" className="btn-ghost" style={{ padding: "3px 10px", fontSize: "0.74rem", color: "#e5e7eb" }} onClick={() => setExtracted(false)}>
                    Reset Preview
                  </button>
                </div>
                <div style={{ fontSize: "1.05rem", fontWeight: 500, color: "#fff", marginBottom: 10 }}>
                  Punjab revenue increased by 16 INR crore from FY2024 (42) to FY2025 (58).
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
                  <span className="cite-pill">[p. 2]</span>
                  <span className="cite-pill">[p. 3 · #1]</span>
                  <span className="cite-pill">Footnote: Excludes returns</span>
                </div>
                <img src="/assets/demo-table-crop.png" alt="300 DPI crop of Punjab row" style={{ width: "100%", borderRadius: 10, border: "2px solid #f2551d", background: "#fff" }} />
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Section 9: Dark Feature Band B — Citation Knowledge Graph */}
      <section className="band-dark" style={{ borderTop: "1px solid rgba(255,255,255,0.06)" }}>
        <div className="container split-2">
          <div className="reveal">
            <div className="eyebrow-accent">Connections</div>
            <h2 className="band-h2" style={{ color: "#ffffff" }}>Every claim you verify connects to its exact source</h2>
            <p className="band-lead">
              PATRAM QA links queries, table cells, 300 DPI crops, and qualifying footnotes into an auditable evidence graph.
            </p>
            <a href="/docs" className="btn-pill-dark" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
          <div ref={graphRef} className={`graph-stage ${graphDrawn ? "drawn" : ""}`} aria-label="Evidence citation graph">
            <div className="graph-bg-prose">
              Financial Results FY2025 (INR crore) · State Revenue Punjab 58 · Financial Results FY2024 (INR crore) · Punjab 42 · 1. Excludes returns · Folio 1 (PDF p.3) · Normalized bounding box provenance · Hard slot verification gate
            </div>
            <svg className="graph-svg" viewBox="0 0 460 360" preserveAspectRatio="none" aria-hidden="true">
              {GRAPH_NODES.map((n) => (
                <path key={n.id} d={n.path} className={`graph-path ${litNode === n.id ? "lit" : ""}`} />
              ))}
            </svg>
            <div className="graph-center-pill">FY2025 Revenue</div>
            {GRAPH_NODES.map((n) => (
              <div
                key={n.id}
                className={`graph-node ${litNode === n.id ? "lit" : ""}`}
                style={n.style}
                onMouseEnter={() => setLitNode(n.id)}
                onMouseLeave={() => setLitNode(null)}
              >
                <strong>{n.title}</strong>
                <span style={{ color: "#9ca3af" }}>{n.sub}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 10: Verification & Audit Cards */}
      <section className="band-light">
        <div className="container split-2">
          <div className="tilt-stage reveal" aria-label="Verification check cards">
            <div className="tilt-card">
              <StatusBadge status="verified" label="TABLE AUDIT" />
              <h4>Does Punjab FY2025 revenue exclude returns?</h4>
              <div style={{ fontSize: "0.78rem", color: "#9ca3af" }}>Yes — linked to Footnote 1 on PDF p. 3</div>
            </div>
            <div className="tilt-card">
              <StatusBadge status="not_found" label="ABSTENTION GATE" />
              <h4>What was Gujarat revenue in FY2025?</h4>
              <div className="mono" style={{ fontSize: "0.78rem", color: "#9ca3af" }}>{`→ "not found" (0 citations)`}</div>
            </div>
            <div className="tilt-card">
              <StatusBadge status="warning" label="INDIC PIVOT" />
              <h4>पंजाब का राजस्व FY2025 में कितना था?</h4>
              <div style={{ fontSize: "0.78rem", color: "#9ca3af" }}>Translation model gated (HTTP 403)</div>
            </div>
          </div>
          <div className="reveal">
            <div className="eyebrow-dark">Evaluation &amp; Audit</div>
            <h2 className="band-h2">Turn dense PDFs into auditable truth</h2>
            <p className="band-lead" style={{ marginBottom: 22 }}>
              Inspect bundled real run artifacts—including FinQA dev retrieval (+8.72 pp, 95% CI [6.39, 11.18]), OCR table failures, and NF4 smoke checks.
            </p>
            <a href="/eval" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
        </div>
      </section>

      {/* Section 11: 4-Step Stacked Showcase */}
      <section className="band-light" id="how-it-works" style={{ paddingTop: 24 }}>
        <div className="container">
          <div className="section-center reveal">
            <div className="eyebrow-dark">How It Works</div>
            <h2 className="band-h2">The more you index, the sharper it gets</h2>
            <p className="band-lead" style={{ margin: "0 auto" }}>One local workbench to parse, index, query, and verify every PDF.</p>
          </div>
          <div className="step-stack-row reveal">
            <div className="step-visual-box">
              {["PDF", "TABLE", "CHART", "JSON"].map((m) => <div key={m} className="circle-mod">{m}</div>)}
            </div>
            <div><span className="step-num">01</span><h3 style={{ fontSize: 22, margin: "6px 0" }}>Ingest</h3><p style={{ color: "#4b5563", margin: 0 }}>Validate PDF signatures, render canonical CropBox pages, and extract tables with normalized polygons.</p></div>
          </div>
          <div className="step-stack-row reveal">
            <div className="step-visual-box" style={{ flexDirection: "column" }}>
              <span className="content-pill-dark" style={{ background: "#1f2937" }}>TABLES</span>
              <span className="content-pill-dark" style={{ background: "#f2551d" }}>CITATIONS</span>
              <span className="content-pill-dark" style={{ background: "#1f2937" }}>CHARTS</span>
            </div>
            <div><span className="step-num">02</span><h3 style={{ fontSize: 22, margin: "6px 0" }}>Organize</h3><p style={{ color: "#4b5563", margin: 0 }}>Store header-expanded rows, parent-child prose chunks, and exact identifier tokens under pinned snapshots.</p></div>
          </div>
          <div className="step-stack-row reveal">
            <div className="step-visual-box">
              <div className="chat-pill-bar" style={{ width: "100%", maxWidth: 400 }}>
                <input readOnly value="Punjab revenue FY2025?" aria-label="Example ask bar" />
                <span className="at-chip">EN · HI</span>
                <span className="send-black" aria-hidden="true">↑</span>
              </div>
            </div>
            <div><span className="step-num">03</span><h3 style={{ fontSize: 22, margin: "6px 0" }}>Ask</h3><p style={{ color: "#4b5563", margin: 0 }}>Query with protected entities, fiscal years, and units so near-misses cannot substitute for missing rows.</p></div>
          </div>
          <div className="step-stack-row reveal" style={{ marginBottom: 0 }}>
            <div className="step-visual-box" style={{ flexDirection: "column" }}>
              <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", justifyContent: "center" }}>
                <span className="cite-pill">[p. 3 · #1]</span>
                <StatusBadge status="verified" label="300 DPI Crop Linked" />
                <StatusBadge status="not_found" label="not found gate" />
              </div>
            </div>
            <div><span className="step-num">04</span><h3 style={{ fontSize: 22, margin: "6px 0" }}>Verify</h3><p style={{ color: "#4b5563", margin: 0 }}>Inspect bounding-box overlays, zoomed 300 DPI crops, canonical JSON traces, or 92 active analytical views.</p></div>
          </div>
        </div>
      </section>

      {/* Section 12: Run on Every Browser */}
      <section className="band-light" style={{ paddingTop: 24 }}>
        <div className="browser-banner reveal">
          <div>
            <h2 className="band-h2" style={{ color: "#fff" }}>Run PATRAM QA on every browser</h2>
            <p style={{ color: "rgba(241,245,249,0.88)", marginBottom: 22 }}>
              Run the FastAPI engine locally on <code>127.0.0.1:8000</code> and inspect your documents from any modern desktop browser.
            </p>
            <div className="eyebrow" style={{ marginBottom: 8 }}>Supported Browsers</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
              {["Chrome", "Safari", "Edge", "Firefox"].map((b) => <span key={b} className="runtime-pill">{b}</span>)}
            </div>
            <div className="eyebrow" style={{ marginBottom: 8 }}>Local Runtimes</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {["Windows", "macOS", "Linux / Docker"].map((r) => <span key={r} className="runtime-pill">{r}</span>)}
            </div>
          </div>
          <div className="device-cluster">
            <div className="laptop-mini">
              <div style={{ padding: "8px 12px", background: "#171a21", borderBottom: "1px solid rgba(255,255,255,0.08)", display: "flex", justifyContent: "space-between", fontSize: "0.7rem", color: "#9ca3af" }}>
                <span>127.0.0.1:8000/app</span>
                <span style={{ color: "#10b981" }}>● Local Ready</span>
              </div>
              <img src="/assets/thumb-table-grid.svg" alt="Workbench table preview" style={{ width: "100%", display: "block" }} />
            </div>
            <div className="laptop-base-mini" />
            <div className="tablet-float">
              <img src="/assets/demo-table-crop.png" alt="Mobile crop view" style={{ width: "100%", borderRadius: 6, background: "#fff", display: "block" }} />
            </div>
          </div>
        </div>
      </section>

      {/* Section 13: 3-Row To-and-Fro Marquee */}
      <section className="band-light" style={{ paddingLeft: 0, paddingRight: 0 }}>
        <div className="container section-center reveal" style={{ padding: "0 24px" }}>
          <div className="eyebrow-dark">Supported Content</div>
          <h2 className="band-h2">Inspect anything with PATRAM QA</h2>
          <div style={{ marginTop: 18 }}>
            <a href="/docs" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
        </div>
        <div style={{ display: "grid", gap: 12 }}>
          <div className="marquee-viewport">
            <div className="marquee-track" style={{ gap: 12 }}>
              {[...ROW_1, ...ROW_1, ...ROW_1].map((lbl, i) => (
                <span key={`r1-${i}`} className="content-pill-dark"><span className="content-pill-dot" />{lbl}</span>
              ))}
            </div>
          </div>
          <div className="marquee-viewport">
            <div className="marquee-track reverse" style={{ gap: 12 }}>
              {[...ROW_2, ...ROW_2, ...ROW_2].map((lbl, i) => (
                <span key={`r2-${i}`} className="content-pill-dark"><span className="content-pill-dot" />{lbl}</span>
              ))}
            </div>
          </div>
          <div className="marquee-viewport">
            <div className="marquee-track fast" style={{ gap: 12 }}>
              {[...ROW_3, ...ROW_3, ...ROW_3].map((lbl, i) => (
                <span key={`r3-${i}`} className="content-pill-dark"><span className="content-pill-dot" />{lbl}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Section 14: Sticky Split Local-First Privacy */}
      <section className="band-light" style={{ borderTop: "1px solid #f1f5f9" }}>
        <div className="container privacy-grid">
          <div className="privacy-sticky">
            <div className="eyebrow-dark">Security Policy</div>
            <h2 className="band-h2">You&apos;re safe with us</h2>
            <p className="band-lead" style={{ marginBottom: 22 }}>
              Everything runs on your local machine. Your PDFs, crops, and indexes never leave your configured boundary.
            </p>
            <a href="/about" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/about"); }}>
              <span className="pill-dot" /> Privacy &amp; Locality
            </a>
          </div>
          <div>
            {[
              {
                title: "100% Local Ownership",
                body: "All PDFs, 300 DPI crops, and indexes stay on local disk under var/. Deleting a version purges unshared stored PDFs, PNGs, and exports.",
              },
              {
                title: "Full Data Portability",
                body: "Export canonical JSON traces, formula-sanitized CSVs, and printable PDF summaries anytime with provenance intact.",
              },
              {
                title: "Deterministic Zero-Hallucination Policy",
                body: "Hard slot verification forces literal \"not found\" when support is missing, and all release limitations stay published openly in /docs.",
              },
            ].map((row, idx) => (
              <div key={row.title} className="privacy-row reveal">
                <div className="dot-matrix-icon" aria-hidden="true">
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                    {[0, 1, 2].map((r) => [0, 1, 2].map((c) => (
                      <circle key={`${r}-${c}`} cx={5 + c * 7} cy={5 + r * 7} r={r === idx || c === 1 ? 2.2 : 1.4} fill={r === idx && c === 1 ? "#F2551D" : "#111827"} />
                    )))}
                  </svg>
                </div>
                <div>
                  <h3 style={{ margin: "0 0 6px", fontSize: 19 }}>{row.title}</h3>
                  <p style={{ margin: 0, color: "#4b5563", fontSize: "0.94rem" }}>{row.body}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 15: Ready to Get Started + MacBook Pro Frame + Dark Footer */}
      <section className="band-dark" style={{ paddingBottom: 0, textAlign: "center" }}>
        <div className="container">
          <h2 className="band-h2" style={{ color: "#fff" }}>Ready to get started?</h2>
          <p style={{ color: "#9ca3af", maxWidth: 500, margin: "0 auto 24px" }}>
            Install locally in 5 steps and inspect real PDF evidence with zero fabricated outcomes.
          </p>
          <div style={{ display: "flex", gap: 16, justifyContent: "center", alignItems: "center", flexWrap: "wrap" }}>
            <a href="/get-started" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
              <span className="pill-dot" /> Get Started
            </a>
            <span style={{ fontSize: "0.84rem", color: "#9ca3af" }}>100% Local · Open Source</span>
          </div>

          <div className="macbook-frame" aria-label="PATRAM QA 3-Pane Workbench preview">
            <div className="macbook-notch" />
            <div style={{ padding: "8px 14px", background: "#14171f", borderBottom: "1px solid rgba(255,255,255,0.08)", display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.72rem", color: "#9ca3af" }}>
              <BrandWordmark height={18} variant="light" />
              <span className="mono">Annual_Report_Demo.pdf · snapshot pinned</span>
              <StatusBadge status="verified" label="Verified" />
            </div>
            <div className="macbook-ui">
              <div className="macbook-col" style={{ background: "#12151c" }}>
                <div style={{ fontWeight: 600, color: "#9ca3af", fontSize: "0.68rem", textTransform: "uppercase", marginBottom: 10 }}>Sources</div>
                <div style={{ padding: 8, borderRadius: 8, border: "1px solid #f2551d", background: "#181b23", marginBottom: 8 }}>
                  <div style={{ fontWeight: 600 }}>Annual_Report_Demo.pdf</div>
                  <div style={{ color: "#9ca3af", fontSize: "0.68rem", marginTop: 2 }}>3 pg · Active</div>
                </div>
                <div style={{ padding: 8, borderRadius: 8, border: "1px dashed rgba(255,255,255,0.14)", color: "#9ca3af", fontSize: "0.7rem" }}>
                  + Add PDF
                </div>
              </div>
              <div className="macbook-col" style={{ background: "#0f1115" }}>
                <div style={{ fontWeight: 600, marginBottom: 10 }}>Punjab ka revenue FY2024 se FY2025 tak kitna badha?</div>
                <div style={{ padding: 12, borderRadius: 12, background: "#171a21", border: "1px solid rgba(255,255,255,0.1)" }}>
                  <div style={{ marginBottom: 8 }}><StatusBadge status="verified" label="Verified" /></div>
                  <div>Punjab revenue changed by <strong>16 INR crore</strong> from FY2024 (42) to FY2025 (58).</div>
                  <div style={{ marginTop: 8, display: "flex", gap: 4, flexWrap: "wrap" }}>
                    <span className="cite-pill">[p. 2]</span>
                    <span className="cite-pill">[p. 3 · #1]</span>
                  </div>
                </div>
              </div>
              <div className="macbook-col" style={{ background: "#12151c" }}>
                <div style={{ fontWeight: 600, color: "#9ca3af", fontSize: "0.68rem", textTransform: "uppercase", marginBottom: 8 }}>Evidence Crop (300 DPI)</div>
                <img src="/assets/demo-table-crop.png" alt="300 DPI table crop" style={{ width: "100%", borderRadius: 8, border: "2px solid #f2551d", background: "#fff", marginBottom: 8 }} />
                <div className="mono" style={{ fontSize: "0.68rem", color: "#9ca3af" }}>
                  quote: &quot;Punjab 58&quot;<br />folio: &quot;1&quot; · PDF p.3
                </div>
              </div>
            </div>
          </div>
          <div className="macbook-lip" />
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
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Limitations &amp; Blockers</a>
            <a href="/eval" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Measured Artifacts</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
