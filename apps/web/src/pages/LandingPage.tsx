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
  { img: "/assets/editorial/rbi-report.webp", title: "Annual Report FY25", tag: "PDF" },
  { img: "/assets/editorial/financial-ledger.webp", title: "Global Markets & GDP", tag: "TABLE" },
  { img: "/assets/editorial/energy-trends.webp", title: "Climate & Energy Trends", tag: "CHART" },
  { img: "/assets/editorial/attention-paper.webp", title: "Attention Is All You Need", tag: "PAPER" },
  { img: "/assets/editorial/indian-policy.webp", title: "Policy & Governance", tag: "INDIC" },
  { img: "/assets/editorial/audit-desk.webp", title: "Audit & Provenance", tag: "CROP" },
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
  { img: "/assets/editorial/financial-ledger.webp", label: "Financial Tables", desc: "Header-expanded occupancy grids keeping units and footnotes linked." },
  { img: "/assets/editorial/rbi-report.webp", label: "Policy PDFs", desc: "Immutable content-addressed snapshots with version retirement." },
  { img: "/assets/editorial/energy-trends.webp", label: "Chart Crops", desc: "300 DPI padded crops with linear/log tick uncertainty checks." },
  { img: "/assets/editorial/attention-paper.webp", label: "Research Papers", desc: "Two-column reading order preserving spanning tables & captions." },
];

const GRAPH_NODES = [
  { id: "n1", img: "/assets/editorial/rbi-report.webp", title: "Annual Report FY25", tag: "PDF", pos: { top: "2%", left: "2%" }, path: "M 250 206 C 200 162, 162 128, 128 96", dot: { x: 128, y: 96 } },
  { id: "n2", img: "/assets/editorial/financial-ledger.webp", title: "Revenue Table p. 3", tag: "TABLE", pos: { top: "2%", right: "2%" }, path: "M 330 206 C 382 162, 418 128, 452 96", dot: { x: 452, y: 96 } },
  { id: "n3", img: "/assets/editorial/audit-desk.webp", title: "Footnote 1: Excl. returns", tag: "CROP", pos: { bottom: "2%", left: "2%" }, path: "M 250 236 C 200 282, 162 314, 128 344", dot: { x: 128, y: 344 } },
  { id: "n4", img: "/assets/editorial/indian-policy.webp", title: "Hinglish Policy Query", tag: "INDIC", pos: { bottom: "2%", right: "2%" }, path: "M 330 236 C 382 282, 418 314, 452 344", dot: { x: 452, y: 344 } },
];

const ROW_1 = ["PDFs", "TABLES", "CHARTS", "FOOTNOTES", "ANNUAL REPORTS", "POLICY DOCS"];
const ROW_2 = ["HINDI (PLANNED)", "TELUGU (GATED)", "TAMIL (GATED)", "BENGALI (GATED)", "MARATHI (GATED)", "HINGLISH PIVOT"];
const ROW_3 = ["300 DPI CROPS", "JSON TRACES", "CITATIONS", "ABSTENTION", "SNAPSHOT PINNING", "92 ACTIVE VIEWS"];

const MODES = ["Patram 1.5 Local", "Hybrid + Rerank", "Strict Abstention", "Table/Chart Vision", "Slot-Protected Pivot"];

function BrowserIcon({ name }: { name: string }) {
  if (name === "Chrome") {
    return (
      <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="10" fill="#EA4335" />
        <path d="M12 12 L21 12 A9 9 0 0 1 7.5 19.8 Z" fill="#FBBC05" />
        <path d="M12 12 L7.5 19.8 A9 9 0 0 1 4.2 7.5 Z" fill="#34A853" />
        <circle cx="12" cy="12" r="4.2" fill="#4285F4" stroke="#FFFFFF" strokeWidth="1.5" />
      </svg>
    );
  }
  if (name === "Safari") {
    return (
      <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="10" fill="#0EA5E9" />
        <polygon points="15.5,8.5 13.5,13.5 8.5,15.5 10.5,10.5" fill="#FFFFFF" />
        <polygon points="15.5,8.5 13.5,13.5 10.5,10.5" fill="#EF4444" />
      </svg>
    );
  }
  if (name === "Edge") {
    return (
      <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="10" fill="#0284C7" />
        <path d="M4 13a8 8 0 0 1 15-4c-2-1-6-1-7 3s2 6 5 6a8 8 0 0 1-13-5Z" fill="#22D3EE" />
      </svg>
    );
  }
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="10" fill="#F97316" />
      <circle cx="12.5" cy="12.5" r="4.5" fill="#6366F1" />
    </svg>
  );
}

function DotMatrixIcon({ variant }: { variant: number }) {
  return (
    <svg width="64" height="64" viewBox="0 0 64 64" fill="none" aria-hidden="true" style={{ flexShrink: 0 }}>
      {[0, 1, 2, 3, 4].map((r) =>
        [0, 1, 2, 3, 4].map((c) => {
          const dx = Math.abs(c - 2);
          const dy = Math.abs(r - 2);
          const active =
            variant === 0
              ? dx + dy <= 2
              : variant === 1
                ? r === 0 || r === 4 || c === 0 || c === 4 || (r === 2 && c === 2)
                : dx === dy || r === 2;
          const accent = r === 2 && c === 2;
          return (
            <circle
              key={`${r}-${c}`}
              cx={10 + c * 11}
              cy={10 + r * 11}
              r={accent ? 4 : active ? 3 : 1.7}
              fill={accent ? "#F2551D" : active ? "#111827" : "#CBD5E1"}
            />
          );
        }),
      )}
    </svg>
  );
}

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
    const onScroll = () => setHeroScroll(Math.min(1, window.scrollY / 680));
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const reveals = document.querySelectorAll(".reveal, .privacy-focus");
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
      { threshold: 0.16 },
    );
    reveals.forEach((el) => io.observe(el));
    if (graphRef.current) io.observe(graphRef.current);
    if (convergeRef.current) io.observe(convergeRef.current);
    return () => io.disconnect();
  }, []);

  const scrollChallenges = (dir: number) => {
    const next = (challengeIdx + dir + CHALLENGES.length) % CHALLENGES.length;
    setChallengeIdx(next);
    if (carouselRef.current) carouselRef.current.scrollTo({ left: next * 356, behavior: "smooth" });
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

      {/* Section 2: Hero Section — Real Editorial Photography + Smooth Scroll Parallax */}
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
            style={{ transform: `scale(${(1 - heroScroll * 0.04).toFixed(3)})` }}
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
                    transform: i % 2 === 0 ? `translateY(${(heroScroll * -20).toFixed(1)}px)` : `translateY(${(heroScroll * -8).toFixed(1)}px)`,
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

      {/* Section 5: Converging Editorial Cards + Interactive @documents Chat Bar */}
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

      {/* Section 6: Particle Transition Statement — Editorial Covers */}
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
              { img: "/assets/editorial/rbi-report.webp", label: "Annual Reports" },
              { img: "/assets/editorial/financial-ledger.webp", label: "Financial Ledgers" },
              { img: "/assets/editorial/energy-trends.webp", label: "Infrastructure & Data" },
              { img: "/assets/editorial/attention-paper.webp", label: "Research Papers" },
            ].map((item, idx) => (
              <div key={item.label} className="rising-card" style={{ transform: `translateY(${idx % 2 === 0 ? -10 : 10}px)` }}>
                <img src={item.img} alt={item.label} />
                <span>{item.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 7: Effortlessly Organized (3-Card Real-World Coverflow Carousel) */}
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

      {/* Section 8: Dark Feature Band A — Editorial Document Photo → Structured Patram Summary */}
      <section className="band-dark">
        <div className="container split-2">
          <div className="reveal">
            <div className="eyebrow-accent">Summarize &amp; Extract</div>
            <h2 className="band-h2" style={{ color: "#ffffff" }}>Verify hours of reading in seconds</h2>
            <p className="band-lead">
              Extract structured values, units, and qualifying footnotes directly from dense PDF tables—then jump straight to the exact 300 DPI crop.
            </p>
            <a href="/docs" className="btn-pill-dark" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
          <div className={`extract-card ${extracted ? "extracted" : ""}`}>
            {!extracted ? (
              <div className="extract-photo-wrap">
                <img src="/assets/editorial/audit-desk.webp" alt="Editorial researcher desk reviewing financial reports" />
                <div className="extract-photo-grad" />
                <button
                  type="button"
                  className="btn-accent extract-btn-center"
                  onClick={() => setExtracted(true)}
                >
                  EXTRACT
                </button>
              </div>
            ) : (
              <div style={{ animation: "fadeSlideIn 260ms ease-out", padding: 6 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <StatusBadge status="verified" label="Verified Summary" />
                  <button type="button" className="btn-ghost" style={{ padding: "3px 10px", fontSize: "0.74rem", color: "#e5e7eb" }} onClick={() => setExtracted(false)}>
                    Reset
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
                <img src="/assets/demo-table-crop.png" alt="300 DPI crop of Punjab row" style={{ width: "100%", borderRadius: 10, border: "2px solid #f2551d", background: "#fff", display: "block" }} />
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Section 9: Layered Citation Knowledge Graph with Real Photography & Depth Blur */}
      <section className="band-dark" style={{ borderTop: "1px solid rgba(255,255,255,0.06)" }}>
        <div className="container graph-layout">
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
          <div ref={graphRef} className={`graph-constellation ${graphDrawn ? "drawn" : ""}`} aria-label="Evidence citation graph">
            <p className="graph-inline-prose">
              In the audited FY2025 annual filing, regional operating performance demonstrated steady expansion relative to the prior period. Reconciled disclosures confirm<br />
              <span className="graph-inline-pill">FY2025 Revenue</span><br />
              rose from 42 INR crore (FY2024) to 58 INR crore (FY2025), a verified variance of 16 INR crore subject to qualifying footnote exclusions on folio 1 (PDF page 3).
            </p>

            {/* Blurred background depth nodes */}
            <div className="graph-depth-node" style={{ top: "36%", left: "-2%" }} aria-hidden="true">
              <img src="/assets/editorial/energy-trends.webp" alt="" />
            </div>
            <div className="graph-depth-node" style={{ top: "40%", right: "-1%" }} aria-hidden="true">
              <img src="/assets/editorial/attention-paper.webp" alt="" />
            </div>

            <svg className="graph-svg" viewBox="0 0 580 440" preserveAspectRatio="none" aria-hidden="true">
              {GRAPH_NODES.map((n) => (
                <g key={n.id}>
                  <path d={n.path} className={`graph-path ${litNode === n.id ? "lit" : ""}`} />
                  <circle cx={n.dot.x} cy={n.dot.y} r="3.5" className={`graph-dot ${litNode === n.id ? "lit" : ""}`} />
                </g>
              ))}
            </svg>

            {GRAPH_NODES.map((n) => (
              <div
                key={n.id}
                className={`graph-photo-node ${litNode === n.id ? "lit" : ""}`}
                style={n.pos}
                onMouseEnter={() => setLitNode(n.id)}
                onMouseLeave={() => setLitNode(null)}
              >
                <img src={n.img} alt={n.title} />
                <div className="graph-photo-meta">
                  <strong>{n.title}</strong>
                  <span className="kb-card-tag">{n.tag}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 10: Verification & Audit Cards — Generously Fanned Tilted Stack */}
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
            <div className="step-visual-box">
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

      {/* Section 12: FULL-BLEED "Run PATRAM QA on every browser" with Real Software Screenshot */}
      <section className="browser-fullbleed">
        <div className="browser-bleed-inner">
          <div className="browser-left reveal">
            <h2 className="band-h2" style={{ color: "#ffffff", fontSize: "clamp(32px, 3.8vw, 44px)" }}>
              Run PATRAM QA on every browser
            </h2>
            <p style={{ color: "rgba(241,245,249,0.9)", marginBottom: 24, maxWidth: 440 }}>
              Start the FastAPI engine locally on <code>127.0.0.1:8000</code> and inspect your PDFs from any modern desktop browser.
            </p>
            <div className="eyebrow" style={{ marginBottom: 8 }}>Supported Browsers</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 18 }}>
              {["Chrome", "Safari", "Edge", "Firefox"].map((b) => (
                <span key={b} className="browser-pill-white"><BrowserIcon name={b} />{b}</span>
              ))}
            </div>
            <div className="eyebrow" style={{ marginBottom: 8 }}>Local Runtimes</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {["Windows", "macOS", "Linux / Docker"].map((r) => <span key={r} className="runtime-pill">{r}</span>)}
            </div>
          </div>
          <div className="browser-right-bleed">
            <div className="laptop-bleed-frame">
              <img src="/assets/software/workbench-full.webp" alt="Actual PATRAM QA 3-pane local workbench screenshot" />
            </div>
            <div className="tablet-bleed-float">
              <img src="/assets/demo-table-crop.png" alt="300 DPI table crop on tablet view" />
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

      {/* Section 14: Sticky Left-Column Privacy Scroll Choreography */}
      <section className="privacy-section">
        <div className="container privacy-grid-tall">
          <div className="privacy-sticky">
            <div className="eyebrow-dark">Security Policy</div>
            <h2 className="band-h2">You&apos;re safe with us</h2>
            <p className="band-lead" style={{ marginBottom: 24 }}>
              Everything runs on your local machine. Your PDFs, crops, and indexes never leave your configured boundary.
            </p>
            <a href="/about" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/about"); }}>
              <span className="pill-dot" /> Privacy &amp; Locality
            </a>
          </div>
          <div className="privacy-scroll-col">
            {[
              {
                title: "100% Local Ownership",
                body: "All PDFs, 300 DPI crops, and indexes stay strictly on your local disk under var/. Deleting a document version purges unshared stored PDFs, rendered PNGs, and exports while preserving any content referenced by another live version.",
              },
              {
                title: "Full Data Portability",
                body: "Export canonical JSON evidence traces, formula-sanitized CSV tables, and printable PDF summaries anytime. Every figure carries physical PDF page, printed folio, unit, and bounding-box coordinates with zero lock-in.",
              },
              {
                title: "Deterministic Zero-Hallucination Policy",
                body: "Hard entity, period, metric, and footnote verification runs before any claim is returned. Absent answers serialize literally as {\"answer\":\"not found\",\"citations\":[]}, and all release limitations stay published openly in /docs.",
              },
            ].map((row, idx) => (
              <div key={row.title} className="privacy-row-tall privacy-focus">
                <DotMatrixIcon variant={idx} />
                <div>
                  <h3 style={{ margin: "0 0 8px", fontSize: 21 }}>{row.title}</h3>
                  <p style={{ margin: 0, color: "#4b5563", fontSize: "0.96rem", lineHeight: 1.65 }}>{row.body}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 15: Ready to Get Started + Real Workbench Screenshot inside MacBook Pro + Dark Footer */}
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

          <div className="macbook-frame" aria-label="Actual PATRAM QA 3-Pane Workbench screenshot">
            <div className="macbook-notch" />
            <img
              src="/assets/software/workbench-full.webp"
              alt="Actual PATRAM QA 3-pane workbench displaying Annual_Report_Demo.pdf, Hinglish Q&A, citation pill, and orange bounding box"
              style={{ width: "100%", display: "block" }}
            />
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
