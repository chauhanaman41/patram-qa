import { useEffect, useRef, useState } from "react";
import { BrandWordmark } from "../components/BrandWordmark";
import { StatusBadge } from "../components/StatusBadge";
import { ThemeToggle } from "../components/ThemeToggle";

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const handle = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
      setCopied(false);
    }
  };
  return (
    <button type="button" className="btn-ghost" style={{ padding: "3px 10px", fontSize: "0.74rem" }} onClick={handle}>
      {copied ? "Copied ✓" : "Copy"}
    </button>
  );
}

const STEPS = [
  {
    id: 1,
    eyebrow: "Step 01",
    title: "Clone Repository & Check Prerequisites",
    body: "Requires Python 3.11 or 3.12, Node.js 22+, Git, and uv. All application data, indexes, and model weights remain local under var/ on your machine.",
    cmdTitle: "PowerShell / Bash",
    cmd: "git clone https://github.com/chauhanaman41/patram-qa.git\ncd patram-qa\npython --version; node --version",
  },
  {
    id: 2,
    eyebrow: "Step 02",
    title: "Install Backend & Frontend Dependencies",
    body: "These commands prepare the native PDF control. For Patram GPU inference and scanned pages, follow the model and OCR setup in docs/operations.md. Keep the model environment separate.",
    cmdTitle: "Environment Setup",
    cmd: "uv sync --locked --extra dev\nnpm ci\nnpm run build",
  },
  {
    id: 3,
    eyebrow: "Step 03",
    title: "Start the Local FastAPI Server",
    body: "Launch Patram bound strictly to 127.0.0.1:8000 (no public exposure without authentication). Use -Native for fast PyMuPDF geometry verification or omit it when local NF4 Patram shards are prepared.",
    cmdTitle: "Start Local Backend",
    cmd: ".\\scripts\\start.ps1 -Native\n# Or with uvicorn directly:\n.\\.venv\\Scripts\\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000",
  },
  {
    id: 4,
    eyebrow: "Step 04",
    title: "Open Workbench & Upload Your First PDF",
    body: "Visit http://127.0.0.1:8000/app, click + Add PDF in the left Sources pane, and ingest an English PDF. Page rendering, layout geometry, and snapshot pinning run locally.",
    cmdTitle: "Local Workbench URL",
    cmd: "http://127.0.0.1:8000/app",
  },
  {
    id: 5,
    eyebrow: "Step 05",
    title: "Ask Questions & Inspect [p. X] Citations",
    body: "Pick a language option, ask a question, and click any inline [p. X] pill to focus the right-pane Evidence Inspector with normalized bbox overlays, 300 DPI crops, and canonical JSON traces. Absent facts return literal \"not found\".",
    cmdTitle: "Example Local Verification Queries",
    cmd: "What was Punjab revenue in FY2025?\nPunjab ka revenue FY2024 se FY2025 tak kitna badha?\nWhat was Gujarat revenue in FY2025?",
  },
];

export function GetStartedPage({ theme, onToggleTheme, onNavigate }: Props) {
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const [progress, setProgress] = useState(0);
  const [activeStep, setActiveStep] = useState(1);
  const [backendStatus, setBackendStatus] = useState<"checking" | "online" | "waiting">("checking");

  useEffect(() => {
    const onScroll = () => {
      if (!wrapRef.current) return;
      const rect = wrapRef.current.getBoundingClientRect();
      const viewH = window.innerHeight;
      const scrollable = Math.max(1, rect.height - viewH * 0.45);
      const passed = Math.max(0, viewH * 0.45 - rect.top);
      const pct = Math.min(100, Math.round((passed / scrollable) * 100));
      setProgress(pct);
      const stepIdx = Math.min(5, Math.max(1, Math.ceil((pct / 100) * 5)));
      setActiveStep(stepIdx);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 2200);
    fetch("http://127.0.0.1:8000/v1/health/ready", { signal: controller.signal })
      .then((r) => {
        if (!cancelled) setBackendStatus(r.ok ? "online" : "waiting");
      })
      .catch(() => {
        if (!cancelled) setBackendStatus("waiting");
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, []);

  const renderVisual = (id: number) => {
    if (id === 1) {
      return (
        <div className="term-card">
          <div className="term-bar"><span>terminal · git clone</span><CopyButton text={STEPS[0].cmd} /></div>
          <pre className="term-body">
            {`$ git clone https://github.com/chauhanaman41/patram-qa.git\nCloning into 'patram-qa'...\n$ cd patram-qa\n$ python --version; node --version\n`}
            <span className="term-hl">Python 3.11+ · Node.js 20+</span>
          </pre>
        </div>
      );
    }
    if (id === 2) {
      return (
        <div className="annot-mock">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
            <strong className="mono" style={{ fontSize: "0.75rem" }}>Environment Checklist</strong>
            <CopyButton text={STEPS[1].cmd} />
          </div>
          <div style={{ display: "grid", gap: 8 }}>
            <div style={{ display: "flex", justifyContent: "space-between", padding: "8px 10px", background: "#181b21", borderRadius: 8 }}>
              <span>Locked Python deps (.venv)</span><StatusBadge status="verified" label="uv sync" />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", padding: "8px 10px", background: "#181b21", borderRadius: 8 }}>
              <span>Web &amp; 100-view build</span><StatusBadge status="verified" label="npm run build" />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", padding: "8px 10px", background: "#181b21", borderRadius: 8 }}>
              <span>Patram 1.5 weights (local only)</span><StatusBadge status="warning" label="var/models/" />
            </div>
          </div>
        </div>
      );
    }
    if (id === 3) {
      return (
        <div className="term-card">
          <div className="term-bar"><span>terminal · uvicorn</span><CopyButton text={STEPS[2].cmd} /></div>
          <pre className="term-body">
            {`PS D:\\Patram> .\\scripts\\start.ps1 -Native\nINFO:     Started server process\nINFO:     Waiting for application startup.\nINFO:     Application startup complete.\nINFO:     Uvicorn running on `}
            <span className="term-hl">http://127.0.0.1:8000</span>
          </pre>
        </div>
      );
    }
    if (id === 4) {
      return (
        <div className="annot-mock" aria-label="Annotated Add PDF button preview">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: 10, borderBottom: "1px solid rgba(255,255,255,0.1)" }}>
            <strong>Sources Pane</strong>
            <div className="hotspot-wrap">
              <span className="hotspot-ring" />
              <span className="btn-accent" style={{ padding: "5px 12px", fontSize: "0.75rem" }}>+ Add PDF</span>
            </div>
          </div>
          <div style={{ marginTop: 10, color: "#f2551d", fontSize: "0.74rem", fontWeight: 700, textAlign: "right" }}>
            ↑ Click here to upload English PDFs
          </div>
          <div style={{ marginTop: 12, padding: 10, borderRadius: 10, background: "#181b21", border: "1px solid rgba(242,85,29,0.45)" }}>
            <div style={{ fontWeight: 600 }}>Annual_Report_Demo.pdf</div>
            <div style={{ color: "#9ca3af", fontSize: "0.72rem", marginTop: 4 }}>3 pg · snapshot pinned · active</div>
          </div>
        </div>
      );
    }
    return (
      <div className="annot-mock" aria-label="Annotated Q&A citation workflow">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <div className="hotspot-wrap" style={{ gap: 6 }}>
            <span className="pin-badge">1</span>
            <span className="mini-badge">Lang: Auto / HI / EN</span>
          </div>
          <StatusBadge status="verified" label="Verified Match" />
        </div>
        <div style={{ padding: 10, background: "#181b21", borderRadius: 10, marginBottom: 10 }}>
          <div>Punjab revenue changed by <strong>16 INR crore</strong>.</div>
          <div style={{ marginTop: 6, display: "flex", alignItems: "center", gap: 6 }}>
            <span className="pin-badge">2</span>
            <span className="hotspot-wrap">
              <span className="hotspot-ring" />
              <span className="cite-pill">[p. 3 · #1]</span>
            </span>
            <span style={{ color: "#9ca3af", fontSize: "0.72rem" }}>Click pill to jump to bbox</span>
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span className="pin-badge">3</span>
          <img src="/assets/demo-table-crop.png" alt="300 DPI table crop preview" style={{ width: "100%", borderRadius: 8, border: "2px solid #f2551d", background: "#fff" }} />
        </div>
      </div>
    );
  };

  return (
    <div className="gs-shell">
      <header className="wb-topbar">
        <div className="wb-topbar-group">
          <a href="/" className="pill-nav-brand" style={{ color: "var(--text)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
            <BrandWordmark height={22} />
          </a>
          <span className="mini-badge">Local Setup Guide</span>
        </div>
        <div className="wb-topbar-group">
          <a href="/" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>← Main Page</a>
          <a href="/docs" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Docs</a>
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      <div className="gs-hero">
        <div className="eyebrow" style={{ color: "var(--color-accent)" }}>Run Locally · Single-Owner Workspace</div>
        <h1>Start inspecting real PDF evidence in 5 steps.</h1>
        <p style={{ color: "var(--muted)", maxWidth: 640, margin: "0 auto" }}>
          This Cloudflare deployment serves the interactive frontend, setup guide, bundled docs, and real run snapshots. Upload your own PDFs by running the FastAPI backend locally on <code>127.0.0.1:8000</code>.
        </p>
        <div style={{ marginTop: 20 }}>
          <div className="gs-progress-pill" aria-live="polite">
            <span className="gs-progress-dot" />
            <span>Step {activeStep} of 5 · {progress}% Complete</span>
          </div>
        </div>
      </div>

      <div ref={wrapRef} className="timeline-wrap">
        <div className="timeline-track" aria-hidden="true">
          <div className="timeline-fill" style={{ height: `${progress}%` }} />
        </div>

        {STEPS.map((s, idx) => {
          const isReached = progress > idx * 20;
          const isFocused = activeStep === s.id || isReached;
          const textLeft = idx % 2 === 0;
          const contentCard = (
            <div className="timeline-card">
              <div className="step-num">{s.eyebrow}</div>
              <h2 style={{ margin: "6px 0 8px", fontSize: "1.3rem" }}>{s.title}</h2>
              <p style={{ color: "var(--muted)", fontSize: "0.94rem", margin: 0 }}>{s.body}</p>
            </div>
          );
          const visualCard = renderVisual(s.id);
          return (
            <section key={s.id} className={`timeline-step ${isFocused ? "active" : ""}`}>
              <div className="timeline-left">{textLeft ? contentCard : visualCard}</div>
              <div className="timeline-node-col">
                <div className={`timeline-node ${isReached ? "reached" : ""}`} aria-hidden="true">
                  {isReached ? "✓" : ""}
                </div>
              </div>
              <div className="timeline-right">{textLeft ? visualCard : contentCard}</div>
            </section>
          );
        })}

        <div className="gs-complete-card">
          <div style={{ marginBottom: 12 }}>
            {backendStatus === "online" ? (
              <StatusBadge status="verified" label="Local Backend Detected (127.0.0.1:8000)" />
            ) : backendStatus === "checking" ? (
              <StatusBadge status="warning" label="Checking localhost:8000…" />
            ) : (
              <StatusBadge status="not_found" label="Waiting for localhost:8000" />
            )}
          </div>
          <h2 style={{ fontSize: "1.9rem", margin: "0 0 10px" }}>You&apos;re ready to inspect real evidence.</h2>
          <p style={{ color: "#9ca3af", maxWidth: 540, margin: "0 auto 24px" }}>
            Open the local workbench once FastAPI is running, or launch Demo Mode inside <code>/app</code> to replay pre-recorded traces from <code>Annual_Report_Demo.pdf</code>.
          </p>
          <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap" }}>
            <a href="/app" className="btn-accent" onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>
              Open Workbench →
            </a>
            <a href="/" className="btn-ghost" style={{ color: "#f9fafb", borderColor: "rgba(255,255,255,0.22)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
              ← Back to Main Page
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
