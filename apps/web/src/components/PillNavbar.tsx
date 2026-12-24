import { useEffect, useState } from "react";
import { BrandWordmark } from "./BrandWordmark";

interface Props {
  onNavigate: (path: string) => void;
}

export function PillNavbar({ onNavigate }: Props) {
  const [openMenu, setOpenMenu] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 36);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const go = (e: React.MouseEvent, path: string) => {
    if (path.startsWith("#")) return;
    e.preventDefault();
    setOpenMenu(false);
    onNavigate(path);
  };

  return (
    <div className="pill-nav-wrap">
      <header className={`pill-nav-light ${scrolled ? "scrolled" : ""}`} aria-label="Primary navigation">
        <a href="/" className="pill-nav-brand" onClick={(e) => go(e, "/")} aria-label="PATRAM QA Home">
          <BrandWordmark height={26} variant="dark" />
        </a>
        <nav className="pill-nav-links" aria-label="Sections">
          <a href="#how-it-works" className="pill-link-dark">How It Works</a>
          <a href="#features" className="pill-link-dark">Features</a>
          <a href="/docs" className="pill-link-dark" onClick={(e) => go(e, "/docs")}>Docs</a>
          <a href="/about" className="pill-link-dark" onClick={(e) => go(e, "/about")}>About</a>
          <button
            type="button"
            className="pill-link-dark"
            aria-expanded={openMenu}
            aria-haspopup="menu"
            onClick={() => setOpenMenu((v) => !v)}
          >
            Resources ▾
          </button>
          {openMenu && (
            <div className="mega-menu-light" role="menu">
              <a href="/get-started" role="menuitem" onClick={(e) => go(e, "/get-started")}>
                <strong>Setup Guide</strong>
                <span>Run FastAPI &amp; Patram 1.5 locally</span>
              </a>
              <a href="/eval" role="menuitem" onClick={(e) => go(e, "/eval")}>
                <strong>Evaluation Audit</strong>
                <span>Measured FinQA dev retrieval &amp; snapshots</span>
              </a>
              <a href="/docs" role="menuitem" onClick={(e) => go(e, "/docs")}>
                <strong>Documentation Portal</strong>
                <span>Bundled specs 01–12, build log &amp; limitations</span>
              </a>
              <a href="/about" role="menuitem" onClick={(e) => go(e, "/about")}>
                <strong>About PATRAM QA</strong>
                <span>Engineering rationale &amp; local-first credits</span>
              </a>
              <a href="https://github.com/chauhanaman41/patram-qa" target="_blank" rel="noreferrer" role="menuitem">
                <strong>GitHub Repository</strong>
                <span>chauhanaman41/patram-qa</span>
              </a>
            </div>
          )}
        </nav>
        <a href="/get-started" className="btn-accent" style={{ padding: "8px 16px", fontSize: "0.76rem", letterSpacing: "0.06em" }} onClick={(e) => go(e, "/get-started")}>
          GET STARTED
        </a>
      </header>
    </div>
  );
}
