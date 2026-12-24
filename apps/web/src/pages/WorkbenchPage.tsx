import { useEffect, useRef, useState } from "react";
import demoTracesRaw from "../data/demoTraces.json";
import {
  apiFetch,
  type AnswerDTO,
  type AnswerViewsDTO,
  type CitationDTO,
  type CollectionDTO,
  type HealthReadyDTO,
  type VersionDTO,
  type ViewDescriptorDTO,
} from "../api/client";

const DEMO_TRACES = demoTracesRaw as { id: string; label: string; locale: string; question: string; source: string; answer: AnswerDTO }[];
import { BrandWordmark } from "../components/BrandWordmark";
import { ClaimList } from "../components/ClaimList";
import { DocumentViewer } from "../components/DocumentViewer";
import { EvidenceModal } from "../components/EvidenceModal";
import { StatusBadge } from "../components/StatusBadge";
import { ThemeToggle } from "../components/ThemeToggle";
import { ViewPicker } from "../components/ViewPicker";

interface ThreadItem {
  id: string;
  answerId?: string;
  question: string;
  locale: string;
  answer?: AnswerDTO;
  error?: string;
  loading?: boolean;
}

interface Props {
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (path: string) => void;
}

export function WorkbenchPage({ theme, onToggleTheme, onNavigate }: Props) {
  const [collections, setCollections] = useState<CollectionDTO[]>([]);
  const [activeColId, setActiveColId] = useState<string>("");
  const [newColName, setNewColName] = useState("");
  const [creatingCol, setCreatingCol] = useState(false);
  const [versions, setVersions] = useState<VersionDTO[]>([]);
  const [selectedVerIds, setSelectedVerIds] = useState<Set<string>>(new Set());
  const [sourceFilter, setSourceFilter] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [mobilePane, setMobilePane] = useState<"sources" | "chat" | "evidence">("chat");

  const [question, setQuestion] = useState(() => new URLSearchParams(window.location.search).get("q") ?? "");
  const [locale, setLocale] = useState(() => new URLSearchParams(window.location.search).get("lang") ?? "auto");
  const [thread, setThread] = useState<ThreadItem[]>([]);
  const [activeAnswer, setActiveAnswer] = useState<AnswerDTO | null>(null);
  const [activeAnswerId, setActiveAnswerId] = useState<string | null>(null);
  const [viewDescriptors, setViewDescriptors] = useState<ViewDescriptorDTO[]>([]);
  const [viewRows, setViewRows] = useState<Record<string, unknown>[]>([]);
  const [datasetDigest, setDatasetDigest] = useState<string | null>(null);
  const [activeCite, setActiveCite] = useState<CitationDTO | null>(null);
  const [viewId, setViewId] = useState(11);
  const [health, setHealth] = useState<HealthReadyDTO | null>(null);
  const [backendOffline, setBackendOffline] = useState<string | null>(null);

  const scope = useRef(0);
  const viewRequest = useRef(0);
  const [uploadNotice, setUploadNotice] = useState("");
  const [viewError, setViewError] = useState("");
  const resetEvidence = () => {
    scope.current++;
    viewRequest.current++;
    setActiveAnswerId(null);
    setActiveAnswer(null);
    setActiveCite(null);
    setThread([]);
    setViewError("");
  };

  const loadCollections = async () => {
    try {
      const [h, data] = await Promise.all([
        apiFetch<HealthReadyDTO>("/v1/health/ready"),
        apiFetch<{ collections: CollectionDTO[] }>("/v1/collections"),
      ]);
      setHealth(h);
      setBackendOffline(null);
      setCollections(data.collections);
      if (!activeColId && data.collections[0]) {
        setActiveColId(data.collections[0].id);
      }
    } catch (err) {
      setBackendOffline(err instanceof Error ? err.message : "Backend API unreachable");
      setThread(
        DEMO_TRACES.map((t) => ({
          id: `demo-${t.id}`,
          question: t.question,
          locale: t.locale,
          answer: t.answer,
        })),
      );
      setActiveAnswer(DEMO_TRACES[1].answer);
      setActiveCite(DEMO_TRACES[1].answer.citations[0] ?? null);
    }
  };

  const loadVersions = async (colId: string) => {
    const token = scope.current;
    if (!colId) {
      setVersions([]);
      setSelectedVerIds(new Set());
      return;
    }
    try {
      const data = await apiFetch<{ versions: VersionDTO[] }>(`/v1/collections/${colId}/documents`);
      if (token !== scope.current) return;
      const activeOnly = data.versions.filter((v) => v.status !== "retired");
      setVersions(activeOnly);
      setSelectedVerIds(new Set(activeOnly.map((v) => v.id)));
    } catch (err) {
      setBackendOffline(err instanceof Error ? err.message : "Failed to load sources");
    }
  };

  useEffect(() => {
    void loadCollections();
  }, []);

  useEffect(() => {
    if (activeColId) {
      resetEvidence();
      setUploadNotice("");
      setVersions([]);
      setSelectedVerIds(new Set());
    }
    void loadVersions(activeColId);
  }, [activeColId]);

  useEffect(() => {
    viewRequest.current++;
    setViewError("");
    setViewDescriptors([]);
    setViewRows([]);
    setDatasetDigest(null);
    if (!activeAnswerId || !activeAnswer || activeAnswer.answer === "not found" || !activeAnswer.dataset_id) {
      setViewDescriptors([]);
      setViewRows([]);
      setDatasetDigest(null);
      return;
    }
    let cancelled = false;
    apiFetch<AnswerViewsDTO>(`/v1/answers/${activeAnswerId}/views`)
      .then((res) => {
        if (cancelled) return;
        setViewDescriptors(res.descriptors ?? []);
        setViewRows(res.rows ?? []);
        setDatasetDigest(res.dataset_digest ?? null);
        if (res.active_view?.id) setViewId(res.active_view.id);
      })
      .catch(() => {
        if (!cancelled) {
          setViewDescriptors([]);
          setViewRows([]);
          setDatasetDigest(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeAnswerId, activeAnswer]);

  const handleSwitchView = async (nextViewId: number) => {
    if (!activeAnswerId || !datasetDigest) return;
    const token = ++viewRequest.current;
    setViewError("");
    try {
      await apiFetch(`/v1/answers/${activeAnswerId}/views`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ view_id: nextViewId, dataset_digest: datasetDigest }),
      });
      if (token === viewRequest.current) setViewId(nextViewId);
    } catch {
      if (token === viewRequest.current) setViewError("Could not switch views. The previous view is still selected.");
    }
  };

  const handleCreateCollection = async () => {
    const name = newColName.trim() || "Research Workspace";
    const col = await apiFetch<CollectionDTO>("/v1/collections", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, locale: "en" }),
    });
    setCollections((prev) => [...prev, col]);
    setActiveColId(col.id);
    setNewColName("");
    setCreatingCol(false);
  };

  const handleUpload = async (file: File, title: string, issuer: string) => {
    let colId = activeColId;
    if (!colId) {
      const col = await apiFetch<CollectionDTO>("/v1/collections", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: "Default Workspace", locale: "en" }),
      });
      colId = col.id;
      setCollections((prev) => [...prev, col]);
      setActiveColId(colId);
    }
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", title);
    fd.append("issuer", issuer);
    const result = await apiFetch<{status: string; page_count: number; warnings: string[]}>(`/v1/collections/${colId}/documents`, { method: "POST", body: fd });
    setUploadNotice([file.name, result.status, result.page_count + " pages", ...result.warnings].join(" · "));
    await loadVersions(colId);
  };

  const handleRetire = async (verId: string) => {
    await apiFetch(`/v1/versions/${verId}`, { method: "DELETE" });
    resetEvidence();
    await loadVersions(activeColId);
  };

  const toggleVer = (id: string) => {
    setSelectedVerIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleAsk = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const q = question.trim();
    if (!q || !activeColId || !selectedVerIds.size || backendOffline) return;
    const token = scope.current;
    const itemId = `${Date.now()}`;
    setThread((prev) => [...prev, { id: itemId, question: q, locale, loading: true }]);
    setQuestion("");
    try {
      const versionIds = [...selectedVerIds];
      const submitted = await apiFetch<{ answer_id: string }>(`/v1/collections/${activeColId}/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q,
          version_ids: versionIds,
          response_locale: locale === "auto" ? undefined : locale,
          requested_view: "auto",
        }),
      });
      const ans = await apiFetch<AnswerDTO>(`/v1/answers/${submitted.answer_id}`);
      if (token !== scope.current) return;
      setThread((prev) =>
        prev.map((it) => (it.id === itemId ? { ...it, answerId: submitted.answer_id, loading: false, answer: ans } : it)),
      );
      setActiveAnswerId(submitted.answer_id);
      setActiveAnswer(ans);
      setActiveCite(ans.citations[0] ?? null);
      if (ans.view?.id) setViewId(ans.view.id);
    } catch (err) {
      setThread((prev) =>
        prev.map((it) =>
          it.id === itemId
            ? { ...it, loading: false, error: err instanceof Error ? err.message : "Query failed" }
            : it,
        ),
      );
    }
  };

  const filteredVersions = versions.filter((v) =>
    `${v.filename} ${v.revision_label} ${v.status}`.toLowerCase().includes(sourceFilter.toLowerCase()),
  );

  return (
    <div className="wb-shell">
      {/* Top Bar */}
      <header className="wb-topbar">
        <div className="wb-topbar-group">
          <a href="/" className="pill-nav-brand" style={{ color: "var(--text)" }} onClick={(e) => { e.preventDefault(); onNavigate("/"); }}>
            <BrandWordmark height={22} />
          </a>
          <select
            aria-label="Workspace collection"
            className="wb-select"
            value={activeColId}
            onChange={(e) => setActiveColId(e.target.value)}
          >
            {collections.length === 0 && <option value="">No collections</option>}
            {collections.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <button type="button" className="btn-ghost" style={{ padding: "5px 10px", fontSize: "0.78rem" }} onClick={() => setCreatingCol((v) => !v)}>
            + Collection
          </button>
          {creatingCol && (
            <div style={{ display: "flex", gap: 6 }}>
              <input
                aria-label="New collection name"
                value={newColName}
                onChange={(e) => setNewColName(e.target.value)}
                placeholder="Collection name"
                className="wb-select"
                style={{ borderRadius: 8 }}
              />
              <button type="button" className="btn-accent" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={handleCreateCollection}>Save</button>
            </div>
          )}
        </div>

        <div className="wb-topbar-group">
          <select aria-label="Language" className="wb-select" value={locale} onChange={(e) => setLocale(e.target.value)}>
            <option value="auto">Auto</option>
            <option value="en">EN</option>
            <option value="hi">HI (हिन्दी)</option>
            <option value="te">TE (తెలుగు)</option>
            <option value="ta">TA (தமிழ்)</option>
            <option value="bn">BN (বাংলা)</option>
            <option value="mr">MR (मराठी)</option>
          </select>
          <a href="/get-started" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>Setup</a>
          <a href="/eval" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/eval"); }}>Eval</a>
          <a href="/docs" className="btn-ghost" style={{ padding: "5px 12px", fontSize: "0.8rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/docs"); }}>Docs</a>
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      {/* Mobile Tabs */}
      <div className="wb-mobile-tabs" role="tablist">
        <button type="button" className={mobilePane === "sources" ? "active" : ""} onClick={() => setMobilePane("sources")}>Sources ({versions.length})</button>
        <button type="button" className={mobilePane === "chat" ? "active" : ""} onClick={() => setMobilePane("chat")}>Chat</button>
        <button type="button" className={mobilePane === "evidence" ? "active" : ""} onClick={() => setMobilePane("evidence")}>Evidence</button>
      </div>

      {/* 3-Pane Split */}
      <div className={`wb-grid ${sidebarOpen ? "" : "sidebar-collapsed"}`}>
        {/* Left Pane: Sources */}
        <aside className={`wb-pane wb-left ${mobilePane !== "sources" ? "hidden-mobile" : ""}`} aria-label="Sources">
          {sidebarOpen && (
            <>
              <div className="wb-pane-head">
                <strong style={{ fontSize: "0.88rem" }}>Sources</strong>
                <div style={{ display: "flex", gap: 6 }}>
                  <button type="button" className="btn-accent" style={{ padding: "5px 11px", fontSize: "0.78rem" }} onClick={() => setUploadOpen(true)}>
                    + Add PDF
                  </button>
                  <button type="button" className="btn-ghost" style={{ padding: "4px 8px", fontSize: "0.75rem" }} onClick={() => setSidebarOpen(false)} aria-label="Collapse sidebar">«</button>
                </div>
              </div>
              <div className="wb-scroll">
                <input
                  type="search"
                  aria-label="Filter sources"
                  placeholder="Filter PDFs…"
                  value={sourceFilter}
                  onChange={(e) => setSourceFilter(e.target.value)}
                  style={{ width: "100%", padding: "6px 10px", borderRadius: 8, border: "1px solid var(--border)", background: "var(--bg)", marginBottom: 10, fontSize: "0.85rem" }}
                />
                {filteredVersions.length === 0 ? (
                  <p style={{ color: "var(--muted)", fontSize: "0.84rem" }}>
                    No PDFs in this collection yet. Click <strong>+ Add PDF</strong> to ingest real documents.
                  </p>
                ) : (
                  filteredVersions.map((v) => (
                    <div key={v.id} className={`source-item ${selectedVerIds.has(v.id) ? "selected" : ""}`}>
                      <label style={{ display: "flex", gap: 8, alignItems: "flex-start", cursor: "pointer" }}>
                        <input
                          type="checkbox"
                          checked={selectedVerIds.has(v.id)}
                          onChange={() => toggleVer(v.id)}
                          style={{ marginTop: 3 }}
                        />
                        <span style={{ fontSize: "0.85rem", fontWeight: 600, wordBreak: "break-word" }}>{v.filename}</span>
                      </label>
                      <div className="source-meta">
                        <span className="mini-badge">{v.page_count} pg</span>
                        <span className="mini-badge">{v.status}</span>
                        <button
                          type="button"
                          onClick={() => void handleRetire(v.id)}
                          style={{ background: "transparent", border: "none", color: "var(--muted)", cursor: "pointer", fontSize: "0.74rem", padding: 0, marginLeft: "auto" }}
                          title="Retire and purge this version"
                        >
                          Retire
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </>
          )}
        </aside>

        {/* Center Pane: Grounded Q&A */}
        <main className={`wb-pane wb-center ${mobilePane !== "chat" ? "hidden-mobile" : ""}`} aria-label="Grounded Q&A">
          <div className="wb-pane-head" style={{ background: "var(--surface)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", fontSize: "0.82rem", color: "var(--muted)" }}>
              {!sidebarOpen && (
                <button type="button" className="btn-ghost" style={{ padding: "3px 8px", fontSize: "0.75rem" }} onClick={() => setSidebarOpen(true)}>» Sources</button>
              )}
              <span><strong style={{ color: "var(--text)" }}>{selectedVerIds.size}</strong> source(s) selected</span>
              <span className="mini-badge">Hybrid + Rerank</span>
              <span className="mini-badge">Lang: {locale.toUpperCase()}</span>
            </div>
            <div>
              {backendOffline ? (
                <StatusBadge status="warning" label="Demo Mode (Offline)" />
              ) : health ? (
                <StatusBadge status="verified" label={health.reader === "native" ? "Native PDF control" : `Patram 1.5 · ${health.precision?.toUpperCase() ?? health.reader} · ${health.storage_backend}`} />
              ) : null}
            </div>
          </div>

          {backendOffline && (
            <div className="demo-banner" role="status">
              <span>
                <strong>Demo Mode — Run locally for live PDFs.</strong> Showing pre-recorded traces from <code>Annual_Report_Demo.pdf</code> (click any <code>[p. X]</code> pill to inspect bbox &amp; 300 DPI crop).
              </span>
              <a href="/get-started" className="btn-accent" style={{ padding: "5px 12px", fontSize: "0.78rem" }} onClick={(e) => { e.preventDefault(); onNavigate("/get-started"); }}>
                Set up locally →
              </a>
            </div>
          )}

          <div className="wb-scroll">

            {uploadNotice && <p role="status">{uploadNotice}</p>}
            {thread.length === 0 && !backendOffline && (
              <div style={{ maxWidth: 560, margin: "48px auto", textAlign: "center", color: "var(--muted)" }}>
                <h1 style={{ color: "var(--text)", fontSize: "1.5rem", marginBottom: 8 }}>Ask across your verified PDFs</h1>
                <p style={{ fontSize: "0.94rem" }}>
                  Upload English PDFs in the Sources pane, then ask in English, Hindi, Telugu, Tamil, Bengali, Marathi, or code-mixed Latin script. Absent facts return literal <code>not found</code>.
                </p>
              </div>
            )}

            {thread.map((item) => (
              <div key={item.id}>
                <div className="msg-user">{item.question}</div>
                <div className="msg-card">
                  {item.loading && <div style={{ color: "var(--muted)", fontSize: "0.9rem" }}>Checking evidence against pinned snapshot…</div>}
                  {item.error && (
                    <div>
                      <StatusBadge status="error" label="Request Error" />
                      <p style={{ fontSize: "0.88rem", color: "var(--status-error)", margin: "8px 0 0" }}>{item.error}</p>
                    </div>
                  )}
                  {item.answer && (
                    <ClaimList
                      answer={item.answer}
                      activeCitationId={activeCite?.id}
                      onSelectCitation={(c) => {
                        setActiveAnswerId(item.answerId ?? null);
                        setActiveAnswer(item.answer ?? null);
                        setActiveCite(c);
                        setMobilePane("evidence");
                      }}
                    />
                  )}
                </div>
              </div>
            ))}

            {activeAnswer && activeAnswer.answer !== "not found" && viewRows.length > 0 && viewDescriptors.length > 0 && (
              <div className="msg-card">
                {viewError && <p role="alert">{viewError}</p>}
                <ViewPicker
                  activeViewId={viewId}
                  descriptors={viewDescriptors}
                  rows={viewRows}
                  onSwitchView={(nextId) => void handleSwitchView(nextId)}
                />
              </div>
            )}
          </div>

          <form className="wb-composer" onSubmit={handleAsk}>
            <div className="composer-box">
              <textarea
                aria-label="Ask a question"
                placeholder="Ask a question in English or an Indian language…"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    void handleAsk();
                  }
                }}
              />
              <button
                type="submit"
                className="send-circle"
                disabled={!question.trim() || !activeColId || !selectedVerIds.size || !!backendOffline}
                aria-label="Submit question"
                title={!activeColId ? "Create a collection and add a PDF first" : "Send"}
              >
                ↑
              </button>
            </div>
          </form>
        </main>

        {/* Right Pane: Evidence Inspector */}
        <div className={`wb-pane ${mobilePane !== "evidence" ? "hidden-mobile" : ""}`} style={{ display: "contents" }}>
          {mobilePane === "evidence" || typeof window === "undefined" || window.innerWidth > 1080 ? (
            <DocumentViewer
              citation={activeCite}
              allCitations={activeAnswer?.citations ?? []}
              onSelect={(c) => setActiveCite(c)}
            />
          ) : null}
        </div>
      </div>

      <EvidenceModal open={uploadOpen} onClose={() => setUploadOpen(false)} onUpload={handleUpload} />
    </div>
  );
}
