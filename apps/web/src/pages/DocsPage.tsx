import { useEffect, useMemo, useRef, useState } from "react";
import staticDocs from "../data/staticDocs.json";
import type { DocDetailDTO } from "../api/client";
import { BrandWordmark } from "../components/BrandWordmark";
import { ThemeToggle } from "../components/ThemeToggle";

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

const BUNDLED_DOCS = staticDocs.docs as DocDetailDTO[];

function slugify(h: string): string {
  return h.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

const GITHUB_BLOB = "https://github.com/chauhanaman41/patram-qa/blob/main/";

function renderInline(text: string): React.ReactNode {
  const tokenRe = /(`[^`]+`|\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*)/g;
  const parts = text.split(tokenRe);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={idx} style={{ background: "var(--surface-hover)", padding: "1px 5px", borderRadius: 4, fontSize: "0.88em" }}>
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    const m = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(part);
    if (m) {
      const label = m[1];
      const href = m[2];
      const resolved = /^https?:\/\//.test(href) ? href : `${GITHUB_BLOB}${href.replace(/^\.\//, "")}`;
      return (
        <a key={idx} href={resolved} target="_blank" rel="noreferrer" style={{ color: "var(--color-accent)", textDecoration: "none", borderBottom: "1px solid rgba(242,85,29,0.35)" }}>
          {label}
        </a>
      );
    }
    return part;
  });
}

function renderMarkdown(md: string) {
  const lines = md.split(/\r?\n/);
  const nodes: React.ReactNode[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (line.startsWith("```") || line.startsWith("~~~")) {
      const fence = line.slice(0, 3);
      const buf: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].startsWith(fence)) {
        buf.push(lines[i]);
        i += 1;
      }
      nodes.push(<pre key={i}><code>{buf.join("\n")}</code></pre>);
      i += 1;
      continue;
    }
    if (line.startsWith("### ")) {
      const txt = line.slice(4);
      nodes.push(<h3 key={i} id={slugify(txt)}>{renderInline(txt)}</h3>);
    } else if (line.startsWith("## ")) {
      const txt = line.slice(3);
      nodes.push(<h2 key={i} id={slugify(txt)}>{renderInline(txt)}</h2>);
    } else if (line.startsWith("# ")) {
      const txt = line.slice(2);
      nodes.push(<h1 key={i} id={slugify(txt)}>{renderInline(txt)}</h1>);
    } else if (line.startsWith("|")) {
      const rows: string[][] = [];
      while (i < lines.length && lines[i].startsWith("|")) {
        const cols = lines[i].split("|").slice(1, -1).map((c) => c.trim());
        if (!cols.every((c) => /^[-:]+$/.test(c))) rows.push(cols);
        i += 1;
      }
      if (rows.length > 0) {
        nodes.push(
          <table key={`tbl-${i}`}>
            <thead><tr>{rows[0].map((c, ci) => <th key={ci}>{renderInline(c)}</th>)}</tr></thead>
            <tbody>{rows.slice(1).map((r, ri) => <tr key={ri}>{r.map((c, ci) => <td key={ci}>{renderInline(c)}</td>)}</tr>)}</tbody>
          </table>,
        );
      }
      continue;
    } else if (line.trim().startsWith("- ") || line.trim().startsWith("* ")) {
      const items: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("* "))) {
        items.push(lines[i].trim().slice(2));
        i += 1;
      }
      nodes.push(<ul key={`ul-${i}`}>{items.map((it, idx) => <li key={idx}>{renderInline(it)}</li>)}</ul>);
      continue;
    } else if (line.trim()) {
      nodes.push(<p key={i}>{renderInline(line)}</p>);
    }
    i += 1;
  }
  return nodes;
}

export function DocsPage({ theme, onToggleTheme, onNavigate }: Props) {
  const [activeSlug, setActiveSlug] = useState(BUNDLED_DOCS[0]?.slug ?? "overview");
  const [search, setSearch] = useState("");
  const searchRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const detail = useMemo(
    () => BUNDLED_DOCS.find((d) => d.slug === activeSlug) ?? BUNDLED_DOCS[0],
    [activeSlug],
  );

  const groups = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = q
      ? BUNDLED_DOCS.filter((d) => `${d.title} ${d.group} ${d.content}`.toLowerCase().includes(q))
      : BUNDLED_DOCS;
    const map = new Map<string, DocDetailDTO[]>();
    filtered.forEach((d) => map.set(d.group, [...(map.get(d.group) ?? []), d]));
    return [...map.entries()];
  }, [search]);

  const headings = useMemo(() => {
    if (!detail) return [];
    return detail.content
      .split(/\r?\n/)
      .filter((l) => l.startsWith("## ") || l.startsWith("### "))
      .map((l) => ({ level: l.startsWith("### ") ? 3 : 2, text: l.replace(/^###?\s+/, "") }));
  }, [detail]);

  return (
    <div className="docs-shell">
      <header className="wb-topbar">
        <div className="wb-topbar-group">
          <a href="/" className="pill-nav-brand" style={{ color: "var(--text)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
            <BrandWordmark height={22} />
          </a>
          <a href="/" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>Home</a>
          <a href="/get-started" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>Setup Guide</a>
          <a href="/eval" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Eval</a>
        </div>
        <div className="wb-topbar-group">
          <input
            ref={searchRef}
            type="search"
            aria-label="Search documentation"
            placeholder="Search docs… (Ctrl+K)"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="wb-select"
            style={{ width: 210 }}
          />
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      <div className="docs-grid">
        <aside className="docs-nav" aria-label="Documentation sections">
          {groups.map(([group, items]) => (
            <div key={group} className="docs-nav-group">
              <h5>{group}</h5>
              {items.map((d) => (
                <button
                  key={d.slug}
                  type="button"
                  className={d.slug === activeSlug ? "active" : ""}
                  onClick={() => setActiveSlug(d.slug)}
                >
                  {d.title}
                </button>
              ))}
            </div>
          ))}
        </aside>

        <article className="docs-article">
          <div style={{ marginBottom: 14 }}>
            <span className="mini-badge">Statically bundled from repository docs/ · Zero API required</span>
          </div>
          {detail ? renderMarkdown(detail.content) : <p style={{ color: "var(--muted)" }}>No documentation matched your filter.</p>}
        </article>

        <aside className="docs-toc" aria-label="On this page">
          <div style={{ fontWeight: 700, color: "var(--text)", marginBottom: 8, textTransform: "uppercase", fontSize: "0.7rem", letterSpacing: "0.08em" }}>
            On This Page
          </div>
          {headings.map((h, i) => (
            <a key={i} href={`#${slugify(h.text)}`} style={{ paddingLeft: h.level === 3 ? 12 : 0 }}>
              {h.text}
            </a>
          ))}
        </aside>
      </div>
    </div>
  );
}
