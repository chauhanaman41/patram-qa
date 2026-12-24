import { useEffect, useMemo, useRef, useState } from "react";
import { apiFetch, type DocDetailDTO, type DocMetaDTO } from "../api/client";
import { ThemeToggle } from "../components/ThemeToggle";

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

function slugify(h: string): string {
  return h.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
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
      nodes.push(<h3 key={i} id={slugify(txt)}>{txt}</h3>);
    } else if (line.startsWith("## ")) {
      const txt = line.slice(3);
      nodes.push(<h2 key={i} id={slugify(txt)}>{txt}</h2>);
    } else if (line.startsWith("# ")) {
      const txt = line.slice(2);
      nodes.push(<h1 key={i} id={slugify(txt)}>{txt}</h1>);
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
            <thead><tr>{rows[0].map((c, ci) => <th key={ci}>{c}</th>)}</tr></thead>
            <tbody>{rows.slice(1).map((r, ri) => <tr key={ri}>{r.map((c, ci) => <td key={ci}>{c}</td>)}</tr>)}</tbody>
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
      nodes.push(<ul key={`ul-${i}`}>{items.map((it, idx) => <li key={idx}>{it}</li>)}</ul>);
      continue;
    } else if (line.trim()) {
      nodes.push(<p key={i}>{line}</p>);
    }
    i += 1;
  }
  return nodes;
}

export function DocsPage({ theme, onToggleTheme, onNavigate }: Props) {
  const [docs, setDocs] = useState<DocMetaDTO[]>([]);
  const [activeSlug, setActiveSlug] = useState("overview");
  const [detail, setDetail] = useState<DocDetailDTO | null>(null);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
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

  useEffect(() => {
    apiFetch<{ docs: DocMetaDTO[] }>("/v1/docs")
      .then((res) => {
        setDocs(res.docs);
        if (res.docs.length > 0 && !res.docs.some((d) => d.slug === activeSlug)) {
          setActiveSlug(res.docs[0].slug);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Docs API unavailable"));
  }, []);

  useEffect(() => {
    if (!activeSlug) return;
    apiFetch<DocDetailDTO>(`/v1/docs/${activeSlug}`)
      .then(setDetail)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load doc"));
  }, [activeSlug]);

  const groups = useMemo(() => {
    const filtered = docs.filter((d) => `${d.title} ${d.group}`.toLowerCase().includes(search.toLowerCase()));
    const map = new Map<string, DocMetaDTO[]>();
    filtered.forEach((d) => map.set(d.group, [...(map.get(d.group) ?? []), d]));
    return [...map.entries()];
  }, [docs, search]);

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
            <span className="brand-mark">P</span>
            <span>Patram 1.5 Docs</span>
          </a>
          <a href="/" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>Home</a>
          <a href="/app" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/app"); }}>Workbench</a>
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
          {error && <p style={{ color: "var(--status-error)" }}>{error}</p>}
          {detail ? renderMarkdown(detail.content) : !error && <p style={{ color: "var(--muted)" }}>Loading documentation…</p>}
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
