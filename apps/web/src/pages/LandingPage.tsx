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
  { img: "/assets/editorial/financial-ledger.webp", title: "Global Markets", tag: "TABLE" },
  { img: "/assets/editorial/energy-trends.webp", title: "Climate & Energy", tag: "CHART" },
  { img: "/assets/editorial/attention-paper.webp", title: "Attention Paper", tag: "PAPER" },
  { img: "/assets/editorial/indian-policy.webp", title: "Policy Archive", tag: "DOCS" },
  { img: "/assets/editorial/audit-desk.webp", title: "Audit Provenance", tag: "CROP" },
];

const DEV_STACK = [
  "FastAPI", "PyMuPDF", "React 19", "TypeScript", "Cloudflare Workers",
  "Python 3.11", "Vite", "Codex", "Antigravity", "Hugging Face", "BharatGen Patram 1.5",
];

const CHALLENGES = [
  { num: "01", title: "Cross-Lingual Entity Drift", body: "Preserving exact English tickers, fiscal years, and legal terms when planning Indic or code-mixed queries.", tag: "EN ↔ HI PIVOT" },
  { num: "02", title: "Table Structure Collapse", body: "Stopping Markdown flatteners from destroying merged headers, rowspan/colspan, and qualifying footnotes.", tag: "HEADER-EXPANDED GRID" },
  { num: "03", title: "Chart Blindness", body: "Inspect chart labels in a 300 DPI crop. Missing legends can leave a comparison unresolved.", tag: "300 DPI VLM CROP" },
  { num: "04", title: "Near-Miss Hallucinations", body: "Blocking plausible-sounding wrong-year or wrong-state answers with a deterministic \"not found\" abstention gate.", tag: "ABSTENTION GATE" },
  { num: "05", title: "Whole-Page vs. Cropped Loss", body: "Combining 120 DPI whole-page layout geometry with 300 DPI padded crops so neither scope nor fine print is lost.", tag: "HYBRID WHOLE + CROP" },
  { num: "06", title: "Brittle Page Provenance", body: "Mapping every claim to both physical PDF page index and printed folio number with clickable bounding boxes.", tag: "FOLIO + INDEX MAP" },
];

const COVERFLOW = [
  { img: "/assets/editorial/financial-ledger.webp", label: "Financial Tables", desc: "Header-expanded occupancy grids keeping units and footnotes linked." },
  { img: "/assets/editorial/rbi-report.webp", label: "Policy PDFs", desc: "Immutable content-addressed snapshots with version retirement." },
  { img: "/assets/editorial/energy-trends.webp", label: "Chart Crops", desc: "Review the source image and labels in a padded crop." },
  { img: "/assets/editorial/attention-paper.webp", label: "Research Papers", desc: "Two-column reading order preserving spanning tables & captions." },
];

/* Asymmetric organic constellation nodes + peripheral ghost nodes */
const GRAPH_NODES = [
  {
    id: "n1",
    img: "/assets/editorial/rbi-report.webp",
    title: "Annual Report FY25",
    tag: "PDF",
    prov: "p. 3 • Folio 1",
    pos: { top: "3%", left: "1%" },
    path: "M 275 216 C 215 175, 165 130, 128 96",
    dot: { x: 128, y: 96 },
  },
  {
    id: "n2",
    img: "/assets/editorial/financial-ledger.webp",
    title: "Revenue Table",
    tag: "TABLE",
    prov: "p. 3 • Table 1 • Cell B2",
    pos: { top: "10%", right: "1%" },
    path: "M 340 216 C 400 175, 435 148, 468 122",
    dot: { x: 468, y: 122 },
  },
  {
    id: "n3",
    img: "/assets/editorial/audit-desk.webp",
    title: "Footnote 1 Caveat",
    tag: "CROP",
    prov: "p. 3 • Excludes returns",
    pos: { bottom: "6%", left: "7%" },
    path: "M 275 236 C 225 292, 185 322, 152 346",
    dot: { x: 152, y: 346 },
  },
  {
    id: "n4",
    img: "/assets/editorial/indian-policy.webp",
    title: "Hinglish Delta",
    tag: "QUERY",
    prov: "FY24→FY25 (+16 Cr)",
    pos: { bottom: "2%", right: "6%" },
    path: "M 340 236 C 392 292, 425 326, 452 356",
    dot: { x: 452, y: 356 },
  },
];

const GHOST_NODES = [
  { id: "g1", img: "/assets/editorial/energy-trends.webp", pos: { top: "40%", left: "-3%" }, path: "M 128 96 L 34 198" },
  { id: "g2", img: "/assets/editorial/attention-paper.webp", pos: { top: "45%", right: "-3%" }, path: "M 468 122 L 560 220" },
  { id: "g3", img: "/assets/editorial/rbi-report.webp", pos: { top: "-4%", left: "40%" }, path: "M 128 96 C 195 55, 235 45, 278 24" },
  { id: "g4", img: "/assets/editorial/financial-ledger.webp", pos: { bottom: "-5%", left: "44%" }, path: "M 152 346 C 220 390, 260 400, 295 426" },
];

const ROW_1 = ["PDFs", "Tables", "Charts", "Footnotes", "Annual Reports", "Policy Docs"];
const ROW_2 = ["Hinglish Pivot", "Entity Glossary", "Exact Codes", "Fiscal Periods", "Unit Checks", "Reading Order"];
const ROW_3 = ["300 DPI Crops", "JSON Traces", "Bounding Boxes", "Abstention Gate", "Snapshot Pinning", "92 Active Views"];

const MODES = TRACES.map(t => t.label);

function StackLogo({ name }: { name: string }) {
  const s = 18;
  return (
    <svg width={s} height={s} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {name === "FastAPI" ? <path d="M13 2 4 14h7l-1 8 9-12h-7l1-8z" /> :
       name === "PyMuPDF" ? <><path d="M6 3h9l4 4v14H6z" /><path d="M14 3v5h5" /></> :
       name === "React 19" ? <><circle cx="12" cy="12" r="2.2" /><ellipse cx="12" cy="12" rx="9" ry="4" /><ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(60 12 12)" /></> :
       name === "TypeScript" ? <><rect x="3" y="3" width="18" height="18" rx="3" /><path d="M8 10h6M11 10v7" /></> :
       name === "Cloudflare Workers" ? <path d="M6.5 17h11a4 4 0 0 0 .8-7.9A5.5 5.5 0 0 0 7.6 8.3 3.5 3.5 0 0 0 6.5 17z" /> :
       name === "Python 3.11" ? <><rect x="4" y="5" width="16" height="6" rx="3" /><rect x="4" y="13" width="16" height="6" rx="3" /></> :
       name === "Vite" ? <path d="M4 5l8 15 8-15-8 3-8-3z" /> :
       <><circle cx="12" cy="12" r="8" /><circle cx="12" cy="12" r="2.5" /></>}
    </svg>
  );
}

function PillIcon({ label }: { label: string }) {
  return (
    <span className="pill-circ-icon" aria-hidden="true">
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round">
        {label.includes("Table") || label.includes("Grid") ? <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 10h18M9 4v16" /></> :
         label.includes("Chart") || label.includes("Views") ? <path d="M5 19V11M12 19V6M19 19v-8" /> :
         label.includes("JSON") || label.includes("Code") ? <path d="M8 6l-4 6 4 6M16 6l4 6-4 6" /> :
         label.includes("Abstention") || label.includes("Gate") || label.includes("Check") ? <><circle cx="12" cy="12" r="9" /><path d="M9 12l2 2 4-4" /></> :
         label.includes("Box") || label.includes("Crop") ? <><rect x="4" y="4" width="16" height="16" rx="2" strokeDasharray="3 2" /></> :
         <><path d="M6 3h9l4 4v14H6z" /><path d="M9 13h6M9 17h4" /></>}
      </svg>
    </span>
  );
}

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
    <svg width="64" height="64" viewBox="0 0 64 64" fill="none" aria-hidden="true" className="dot-matrix-lg">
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
              r={accent ? 4.1 : active ? 3.1 : 1.7}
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
  const [noRecording, setNoRecording] = useState(false);
  const [cfIdx, setCfIdx] = useState(0);
  const [extracted, setExtracted] = useState(false);
  const [litNode, setLitNode] = useState<string | null>(null);
  const [centerLit, setCenterLit] = useState(false);
  const [graphDrawn, setGraphDrawn] = useState(false);
  const [cardsConverged, setCardsConverged] = useState(false);
  const [macVisible, setMacVisible] = useState(false);
  const [challengeIdx, setChallengeIdx] = useState(0);
  const [activeAuditIdx, setActiveAuditIdx] = useState<number | null>(null);

  const carouselRef = useRef<HTMLDivElement | null>(null);
  const convergeRef = useRef<HTMLDivElement | null>(null);
  const graphRef = useRef<HTMLDivElement | null>(null);
  const macRef = useRef<HTMLDivElement | null>(null);

  const activeTrace = TRACES.find((t) => t.id === selectedTraceId) ?? TRACES[0];
  const activeMode = activeTrace.label;
  const replay = (t: DemoTrace) => {
    setNoRecording(false);
    setSelectedTraceId(t.id);
    setQueryInput(t.question);
    setSandboxOpen(true);
    setModeOpen(false);
  };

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
      setMacVisible(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            if (entry.target === graphRef.current) setGraphDrawn(true);
            if (entry.target === convergeRef.current) setCardsConverged(true);
            if (entry.target === macRef.current) setMacVisible(true);
          }
        });
      },
      { threshold: 0.16 },
    );
    reveals.forEach((el) => io.observe(el));
    if (graphRef.current) io.observe(graphRef.current);
    if (convergeRef.current) io.observe(convergeRef.current);
    if (macRef.current) io.observe(macRef.current);
    return () => io.disconnect();
  }, []);

  const scrollChallenges = (dir: number) => {
    const next = (challengeIdx + dir + CHALLENGES.length) % CHALLENGES.length;
    setChallengeIdx(next);
    if (carouselRef.current) {
      const cardW = 356;
      carouselRef.current.scrollTo({ left: next * cardW, behavior: "smooth" });
    }
  };

  const handleSandboxSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = queryInput.trim().toLowerCase();
    const match = TRACES.find(t => t.question.trim().toLowerCase() === q);
    if (match) replay(match);
    else {
      setSandboxOpen(false);
      setNoRecording(true);
      setModeOpen(false);
    }
  };

  const cfPrev = () => setCfIdx((i) => (i - 1 + COVERFLOW.length) % COVERFLOW.length);
  const cfNext = () => setCfIdx((i) => (i + 1) % COVERFLOW.length);
  const leftCf = (cfIdx - 1 + COVERFLOW.length) % COVERFLOW.length;
  const rightCf = (cfIdx + 1) % COVERFLOW.length;

  const isEdgeLit = (id: string) => centerLit || litNode === id;
  const anyLit = centerLit || litNode !== null;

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
                  <div className="kb-card-img-wrap">
                    <img src={card.img} alt={card.title} loading="eager" style={{ animationDelay: `${i * 60}ms` }} />
                  </div>
                  <div className="kb-card-meta">
                    <span>{card.title}</span>
                    <span className="kb-card-tag">{card.tag}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Section 3: Built & Verified With Marquee */}
      <section className="marquee-band" aria-label="Built and verified with">
        <div className="eyebrow-dark" style={{ textAlign: "center", marginBottom: 18 }}>Built &amp; Verified With</div>
        <div className="marquee-viewport edge-fade">
          <div className="marquee-track">
            {[...DEV_STACK, ...DEV_STACK].map((name, i) => (
              <span key={`${name}-${i}`} className="marquee-logo-item">
                <StackLogo name={name} />
                <span>{name}</span>
              </span>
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
              <span className="stat-pill-item"><span className="pill-dot" /> Slot-Protected Glossary</span>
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
                <span className="mech-tag">{ch.tag}</span>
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

      {/* Section 5: Converging Deck + Interactive @documents Chat Bar */}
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
            Recorded PDF demo · Example: <strong style={{ color: "#111827" }}>{activeMode}</strong>
          </div>

          <form className="chat-pill-bar" onSubmit={handleSandboxSubmit}>
            <input
              aria-label="Ask a pre-recorded query"
              placeholder="Select a recorded question below"
              value={queryInput}
              onChange={(e) => {setQueryInput(e.target.value); setSandboxOpen(false); setNoRecording(false);}}
            />
            <span className="at-chip">@documents</span>
            <button type="button" className="circle-arrow" style={{ width: 32, height: 32 }} onClick={() => setModeOpen((v) => !v)} aria-label="Choose recorded example">▾</button>
            <button type="submit" className="send-black" aria-label="Run pre-recorded demo">↑</button>
            {modeOpen && (
              <div className="mode-menu" role="menu">
                {MODES.map((m, index) => (
                  <button key={m} type="button" role="menuitem" className={activeMode === m ? "active" : ""} onClick={() => { replay(TRACES[index]); }}>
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
                onClick={() => { replay(t); }}
              >
                {t.label}
              </button>
            ))}
          </div>

          {noRecording && <p role="status">No recording matches this question. Select an example or <a href="/app">use the local workbench</a> to ask your own.</p>}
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

      {/* Section 6: Display Statement Divider */}
      <section className="particle-band">
        <ParticleField />
        <div className="container reveal">
          <div className="statement-display-wrap">
            <h2 className="statement-display" style={{ color: "#111827" }}>Parsed. Indexed. Grounded.</h2>
            <p style={{ position: "relative", zIndex: 2, fontSize: "1.05rem", color: "#4b5563", margin: "14px auto 0", maxWidth: 520 }}>
              Every table cell, chart tick, and footnote remains anchored to its source page.
            </p>
          </div>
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

      {/* Section 7: Effortlessly Organized (3-Card Coverflow) */}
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

      {/* Section 8: Summarize & Extract Morph */}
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
              <div className="extract-result-panel">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <StatusBadge status="verified" label="Verified Extraction" />
                  <button type="button" className="btn-ghost" style={{ padding: "4px 12px", fontSize: "0.75rem", color: "#f3f4f6" }} onClick={() => setExtracted(false)}>
                    View Original
                  </button>
                </div>
                <table className="extract-table">
                  <thead>
                    <tr><th>State</th><th>FY2024</th><th>FY2025</th><th>Delta</th></tr>
                  </thead>
                  <tbody>
                    <tr><td>Punjab</td><td className="tabular">42 INR Cr</td><td className="tabular" style={{ color: "#f2551d", fontWeight: 600 }}>58 INR Cr</td><td className="tabular" style={{ color: "#10b981", fontWeight: 600 }}>+16</td></tr>
                  </tbody>
                </table>
                <div style={{ fontSize: "0.78rem", color: "#9ca3af", margin: "10px 0 12px" }}>
                  Footnote 1: Excludes returns (linked automatically from page footer)
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                  <button type="button" className="cite-pill" onClick={() => setExtracted(false)}>[p. 3]</button>
                  <span className="cite-pill">[p. 2]</span>
                  <span className="mini-badge">300 DPI Crop Verified</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Section 9: Asymmetric Interactive Evidence Knowledge Graph */}
      <section className="band-dark" style={{ borderTop: "1px solid rgba(255,255,255,0.06)" }}>
        <div className="container graph-layout">
          <div className="reveal">
            <div className="eyebrow-accent">Connections</div>
            <h2 className="band-h2" style={{ color: "#ffffff" }}>Every claim you verify connects to its exact source</h2>
            <p className="band-lead">
              Hover the highlighted pill or any source card to trace exact provenance lines across pages, tables, footnotes, and queries.
            </p>
            <a href="/docs" className="btn-pill-dark" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
          <div ref={graphRef} className={`graph-constellation ${graphDrawn ? "drawn" : ""}`} aria-label="Interactive evidence citation graph">
            <p className="graph-inline-prose">
              In the audited FY2025 annual filing, regional operating performance expanded relative to the prior period. Reconciled disclosures confirm<br />
              <button
                type="button"
                className={`graph-inline-pill ${centerLit ? "lit" : ""}`}
                onMouseEnter={() => setCenterLit(true)}
                onMouseLeave={() => setCenterLit(false)}
                onFocus={() => setCenterLit(true)}
                onBlur={() => setCenterLit(false)}
              >
                FY2025 revenue
              </button>
              <br />
              rose from 42 INR crore (FY2024) to 58 INR crore (FY2025), a net variance of 16 INR crore subject to Footnote 1 exclusions on folio 1 (PDF p. 3).
            </p>

            <svg className="graph-svg" viewBox="0 0 600 450" preserveAspectRatio="none" aria-hidden="true">
              {GHOST_NODES.map((g) => (
                <path key={g.id} d={g.path} className={`graph-ghost-path ${anyLit ? "dim" : ""}`} />
              ))}
              {GRAPH_NODES.map((n) => (
                <g key={n.id}>
                  <path d={n.path} className={`graph-path ${isEdgeLit(n.id) ? "lit" : anyLit ? "dim" : ""}`} />
                  <circle cx={n.dot.x} cy={n.dot.y} r="3.5" className={`graph-dot ${isEdgeLit(n.id) ? "lit" : ""}`} />
                </g>
              ))}
            </svg>

            {GHOST_NODES.map((g) => (
              <div key={g.id} className="graph-depth-node" style={g.pos} aria-hidden="true">
                <img src={g.img} alt="" />
              </div>
            ))}

            {GRAPH_NODES.map((n) => (
              <div
                key={n.id}
                className={`graph-photo-node ${isEdgeLit(n.id) ? "lit" : anyLit ? "dim" : ""}`}
                style={n.pos}
                onMouseEnter={() => setLitNode(n.id)}
                onMouseLeave={() => setLitNode(null)}
              >
                <img src={n.img} alt={n.title} />
                <div className="graph-photo-meta">
                  <strong>{n.title}</strong>
                  <span className="kb-card-tag">{n.tag}</span>
                </div>
                {isEdgeLit(n.id) && <div className="graph-prov-tag">{n.prov}</div>}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 10: Verification & Audit Cards — Stationary Hitboxes (ZERO Oscillation Glitch!) */}
      <section className="band-light">
        <div className="container split-2">
          <div className="audit-stage reveal" aria-label="Verification check cards">
            {[
              {
                cls: "slot-1",
                status: "verified" as const,
                badge: "TABLE AUDIT",
                q: TRACES[0].question,
                sub: TRACES[0].answer.answer,
              },
              {
                cls: "slot-2",
                status: "not_found" as const,
                badge: "ABSTENTION GATE",
                q: "What was Gujarat revenue in FY2025?",
                sub: '→ "not found" (0 citations)',
              },
              {
                cls: "slot-3",
                status: "verified" as const,
                badge: "CROSS-PAGE CHANGE",
                q: TRACES[1].question,
                sub: TRACES[1].answer.answer,
              },
            ].map((card, i) => (
              <div
                key={card.badge}
                className={`audit-hitbox ${card.cls} ${activeAuditIdx === i ? "active" : ""}`}
                onMouseEnter={() => setActiveAuditIdx(i)}
                onMouseLeave={() => setActiveAuditIdx(null)}
                onClick={() => setActiveAuditIdx(activeAuditIdx === i ? null : i)}
              >
                <div className="audit-card-inner">
                  <StatusBadge status={card.status} label={card.badge} />
                  <h4>{card.q}</h4>
                  <div className="audit-sub">{card.sub}</div>
                </div>
              </div>
            ))}
          </div>
          <div className="reveal">
            <div className="eyebrow-dark">Evaluation &amp; Audit</div>
            <h2 className="band-h2">Turn dense PDFs into auditable truth</h2>
            <p className="band-lead" style={{ marginBottom: 22 }}>
              On 1,147 held-out FinQA questions, indexing headers raised complete top-five evidence retrieval from 28.68% to 39.93%. See the retrieval, scan and reader checks.
            </p>
            <a href="/eval" className="btn-pill-white" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>
              <span className="pill-dot" /> Discover
            </a>
          </div>
        </div>
      </section>

      {/* Section 11: "The more you index, the sharper it gets" — Clean 2-Column 4-Step Grid */}
      <section className="band-light" id="how-it-works" style={{ paddingTop: 24 }}>
        <div className="how-container">
          <div className="section-center reveal">
            <div className="eyebrow-dark">How It Works</div>
            <h2 className="band-h2">The more you index, the sharper it gets</h2>
            <p className="band-lead" style={{ margin: "0 auto" }}>One local workbench to parse, index, query, and verify every PDF.</p>
          </div>

          {/* Row 01: Ingest */}
          <div className="how-row reveal">
            <div className="how-stage">
              <div className="how-icon-strip">
                {[
                  { lbl: "PDF", icon: <><path d="M6 3h9l4 4v14H6z" /><path d="M14 3v5h5" /></> },
                  { lbl: "TABLE", icon: <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 10h18M9 4v16" /></> },
                  { lbl: "CHART", icon: <path d="M5 19V11M12 19V5M19 19v-8" /> },
                  { lbl: "JSON", icon: <path d="M9 5c-2 0-3 1-3 3v2c0 1-1 2-2 2 1 0 2 1 2 2v2c0 2 1 3 3 3M15 5c2 0 3 1 3 3v2c0 1 1 2 2 2-1 0-2 1-2 2v2c0 2-1 3-3 3" /> },
                ].map((tile) => (
                  <div key={tile.lbl} className="how-circle-tile">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#111827" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      {tile.icon}
                    </svg>
                    <span>{tile.lbl}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="how-text">
              <span className="step-num">01</span>
              <h3>Ingest</h3>
              <p>Validate PDF signatures, render canonical CropBox pages, and extract tables with normalized polygons.</p>
            </div>
          </div>

          {/* Row 02: Organize */}
          <div className="how-row reveal">
            <div className="how-stage">
              <div className="how-pill-stack">
                <span className="how-org-pill">TABLES</span>
                <span className="how-org-pill active">CITATIONS</span>
                <span className="how-org-pill">CHARTS</span>
              </div>
            </div>
            <div className="how-text">
              <span className="step-num">02</span>
              <h3>Organize</h3>
              <p>Store header-expanded rows, parent-child prose chunks, and exact codes under pinned snapshots.</p>
            </div>
          </div>

          {/* Row 03: Ask */}
          <div className="how-row reveal">
            <div className="how-stage">
              <div className="how-ask-widget">
                <div className="how-ask-input">
                  <span>Punjab revenue FY2025?</span>
                  <span className="how-ask-btn" aria-hidden="true">↑</span>
                </div>
                <div className="how-ask-drop">
                  <div>English</div>
                  <div>Hindi (Glossary Pivot)</div>
                  <div>Hinglish Pivot</div>
                  <div className="active">Local 1.5</div>
                </div>
              </div>
            </div>
            <div className="how-text">
              <span className="step-num">03</span>
              <h3>Ask</h3>
              <p>Query with protected entities, fiscal years, and units so near-misses cannot substitute for missing rows.</p>
            </div>
          </div>

          {/* Row 04: Verify */}
          <div className="how-row reveal" style={{ marginBottom: 0 }}>
            <div className="how-stage">
              <div className="how-verify-stack">
                <div className="how-v-depth back-2" />
                <div className="how-v-depth back-1" />
                <div className="how-v-front">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                    <StatusBadge status="verified" label="Verified" />
                    <span className="cite-pill">[p. 3]</span>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: "0.92rem", color: "#111827", marginBottom: 6 }}>
                    Punjab revenue: 58 INR crore
                  </div>
                  <div style={{ fontSize: "0.76rem", color: "#6b7280" }}>300 DPI Crop Linked · Footnote 1</div>
                </div>
              </div>
            </div>
            <div className="how-text">
              <span className="step-num">04</span>
              <h3>Verify</h3>
              <p>Inspect bounding-box overlays, zoomed 300 DPI crops, canonical JSON traces, or 92 active views.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Section 12: FULL-BLEED "Run PATRAM QA on every browser" (Clean Desktop Screenshot, No Stray Mini-Box!) */}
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
              <img src="/assets/software/workbench-full.webp" alt="Populated PATRAM QA 3-pane local workbench screenshot" />
            </div>
          </div>
        </div>
      </section>

      {/* Section 13: 3-Row To-and-Fro Marquee (Clean Capabilities + Icons) */}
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
              {[...ROW_1, ...ROW_1, ...ROW_1, ...ROW_1].map((lbl, i) => (
                <span key={`r1-${i}`} className="content-pill-dark"><PillIcon label={lbl} />{lbl}</span>
              ))}
            </div>
          </div>
          <div className="marquee-viewport">
            <div className="marquee-track reverse" style={{ gap: 12 }}>
              {[...ROW_2, ...ROW_2, ...ROW_2, ...ROW_2].map((lbl, i) => (
                <span key={`r2-${i}`} className="content-pill-dark"><PillIcon label={lbl} />{lbl}</span>
              ))}
            </div>
          </div>
          <div className="marquee-viewport">
            <div className="marquee-track fast" style={{ gap: 12 }}>
              {[...ROW_3, ...ROW_3, ...ROW_3, ...ROW_3].map((lbl, i) => (
                <span key={`r3-${i}`} className="content-pill-dark"><PillIcon label={lbl} />{lbl}</span>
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

      {/* Section 15: Ready to Get Started + Scroll-Rising MacBook Pro Frame + Footer */}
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

          <div ref={macRef} className={`macbook-rise ${macVisible ? "in-view" : ""}`}>
            <div className="macbook-frame" aria-label="Populated PATRAM QA 3-Pane Workbench screenshot">
              <div className="macbook-notch" />
              <img
                src="/assets/software/workbench-full.webp"
                alt="Populated PATRAM QA 3-pane workbench displaying Annual_Report_Demo.pdf, verified Q&A thread, and 300 DPI crop"
                style={{ width: "100%", display: "block" }}
              />
            </div>
            <div className="macbook-lip" />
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
            <a href="/docs" onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Limitations &amp; Blockers</a>
            <a href="/eval" onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Measured Artifacts</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
