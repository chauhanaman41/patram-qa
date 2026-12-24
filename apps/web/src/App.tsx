import { useEffect, useState } from "react";
import type { ViewDescriptorDTO } from "./api/client";
import { apiFetch, type AnswerDTO, type CitationDTO, type CollectionDTO } from "./api/client";
import { ClaimList } from "./components/ClaimList";
import { DocumentViewer } from "./components/DocumentViewer";
import { ViewPicker } from "./components/ViewPicker";

type RouteTab = "library" | "ask" | "answer" | "runs";

export function App() {
  const [tab, setTab] = useState<RouteTab>("library");
  const [collections, setCollections] = useState<CollectionDTO[]>([]);
  const [activeColId, setActiveColId] = useState<string>("");
  const [colName, setColName] = useState("Annual Reports");
  const [question, setQuestion] = useState("");
  const [locale, setLocale] = useState("en");
  const [answer, setAnswer] = useState<AnswerDTO | null>(null);
  const [selectedCite, setSelectedCite] = useState<CitationDTO | null>(null);
  const [viewId, setViewId] = useState(11);
  const [statusMsg, setStatusMsg] = useState("");
  const [catalog, setCatalog] = useState<{answerId:string; dataset_digest:string; rows:Record<string, unknown>[]; descriptors:ViewDescriptorDTO[]} | null>(null);
  const [busy, setBusy] = useState(false);

  const [reader,setReader]=useState("");
  const [run,setRun]=useState<{available:boolean;questions:number;pages:number;scores:Record<string,{complete:number;complete_at_5:number}>} | null>(null);
  useEffect(() => {
    void refreshCollections();
    apiFetch<{reader:string}>("/v1/health/ready").then(r=>setReader(r.reader==="native"?"Native PDF reader":"Patram 1.5")).catch(()=>setReader("Offline"));
  }, []);
  useEffect(()=>{
    if(tab==="runs") apiFetch<NonNullable<typeof run>>("/v1/runs/finqa").then(setRun).catch(()=>setStatusMsg("Could not read evaluation results"));
  },[tab]);
  async function perform(action: () => Promise<void>) {
    setBusy(true);
    try { await action(); }
    catch (err) { setStatusMsg(err instanceof Error ? err.message : "Request failed"); }
    finally { setBusy(false); }
  }

  async function refreshCollections() {
    try {
      const data = await apiFetch<{ collections: CollectionDTO[] }>("/v1/collections");
      setCollections(data.collections);
      if (!activeColId && data.collections[0]) setActiveColId(data.collections[0].id);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load collections");
    }
  }

  async function handleCreateCollection() {
    const col = await apiFetch<CollectionDTO>("/v1/collections", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: colName, locale: "en" }),
    });
    setActiveColId(col.id);
    setStatusMsg(`Created collection: ${col.name}`);
    await refreshCollections();
  }

  async function handleUpload(file: File | undefined) {
    if (!file || !activeColId) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", file.name.replace(/\.pdf$/i, ""));
    setStatusMsg(`Uploading ${file.name}...`);
    const res = await apiFetch<{ page_count: number; claim_count: number }>(`/v1/collections/${activeColId}/documents`, {
      method: "POST",
      body: fd,
    });
    setStatusMsg(`Ingested ${file.name}: ${res.page_count} page(s), ${res.claim_count} claim(s).`);
  }

  async function handleAsk() {
    if (!activeColId || !question.trim()) return;
    setAnswer(null);
    setCatalog(null);
    setSelectedCite(null);
    setStatusMsg("Checking evidence...");
    const submitted = await apiFetch<{ answer_id: string }>(`/v1/collections/${activeColId}/questions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, response_locale: locale, requested_view: "auto" }),
    });
    const ans = await apiFetch<AnswerDTO>(`/v1/answers/${submitted.answer_id}`);
    setAnswer(ans);
    if (ans.view?.id) {
      const data = await apiFetch<NonNullable<typeof catalog>>(`/v1/answers/${submitted.answer_id}/views`);
      setCatalog({...data, answerId: submitted.answer_id});
      setViewId(ans.view.id);
    }
    setStatusMsg("");
    setTab("answer");
  }

  async function switchView(id: number) {
    if (!catalog || busy) return;
    const plan = await apiFetch<{id:number}>(`/v1/answers/${catalog.answerId}/views`, {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({view_id:id,dataset_digest:catalog.dataset_digest}),
    });
    setViewId(plan.id);
    setStatusMsg("");
  }

  return (
    <div>
      <header className="topbar">
        <strong>Evidence QA &nbsp; / &nbsp; {reader}</strong>
        <nav aria-label="Primary navigation">
          {(["library", "ask", "answer", "runs"] as RouteTab[]).map((r) => (
            <button key={r} type="button" className={`nav-btn ${tab === r ? "active" : ""}`} onClick={() => setTab(r)}>
              {r === "library" ? "Library" : r === "ask" ? "Ask" : r === "answer" ? "Answer" : "Runs"}
            </button>
          ))}
        </nav>
      </header>
      <div role="status" aria-live="polite" style={{ padding: "6px 20px", fontSize: "0.9rem", color: "#475569" }}>
        {statusMsg}
      </div>

      {tab === "library" && (
        <main className="panel" style={{ maxWidth: 960, margin: "16px auto" }}>
          <h1>Document Library</h1>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
            <input aria-label="Collection name" value={colName} onChange={(e) => setColName(e.target.value)} style={{ padding: "6px 8px", border: "1px solid #cbd5e1", borderRadius: 4 }} />
            <button type="button" className="btn-primary" disabled={busy} onClick={()=>perform(handleCreateCollection)}>Create Collection</button>
            <button type="button" className="btn-secondary" onClick={refreshCollections}>Refresh</button>
          </div>
          {collections.length > 0 && (
            <div style={{ marginBottom: 12 }}>
              <label htmlFor="col-select">Active collection: </label>
              <select id="col-select" value={activeColId} disabled={busy} onChange={(e) => {setActiveColId(e.target.value);setAnswer(null);setSelectedCite(null);setCatalog(null);}}>
                {collections.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
          )}
          <div>
            <label htmlFor="pdf-upload"><strong>Upload PDF: </strong></label>
            <input id="pdf-upload" disabled={busy || !activeColId} type="file" accept="application/pdf" onChange={(e) => perform(()=>handleUpload(e.target.files?.[0]))} />
          </div>
        </main>
      )}

      {tab === "ask" && (
        <main className="panel" style={{ maxWidth: 960, margin: "16px auto" }}>
          <h1>Ask Across Documents</h1><p>{collections.find(c=>c.id===activeColId)?.name ?? "Create a collection in the Library first."}</p>
          <div style={{ marginBottom: 10 }}>
            <label htmlFor="locale-select">Language: </label>
            <select id="locale-select" value={locale} onChange={(e) => setLocale(e.target.value)}>
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="bn">Bengali (বাংলা)</option>
              <option value="ta">Tamil (தமிழ்)</option>
              <option value="te">Telugu (తెలుగు)</option>
              <option value="mr">Marathi (मराठी)</option>
            </select>
          </div>
          <textarea
            aria-label="Question"
            rows={3}
            style={{ width: "100%", padding: 10, border: "1px solid #cbd5e1", borderRadius: 6 }}
            placeholder="Ask in English, Hindi, Bengali, Tamil, Telugu, Marathi, Hinglish, Tanglish or Tenglish..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button type="button" disabled={busy || !activeColId || !question.trim()} className="btn-primary" style={{ marginTop: 10 }} onClick={()=>perform(handleAsk)}>Submit Question</button>
        </main>
      )}

      {tab === "answer" && (
        <main className="workspace">
          <section className="panel">
            <h1>Answer</h1>
            {answer ? (
              <>
                <ClaimList answer={answer} onSelectCitation={setSelectedCite} />
                {answer.answer !== "not found" && catalog && catalog.rows.length > 0 && (
                  <ViewPicker activeViewId={viewId} rows={catalog.rows} descriptors={catalog.descriptors} onSwitchView={id=>perform(()=>switchView(id))} />
                )}
              </>
            ) : (
              <p>Submit a question to inspect verified claims and citations.</p>
            )}
          </section>
          <DocumentViewer
            citation={selectedCite}
            allCitations={answer?.citations ?? []}
            onSelect={setSelectedCite}
          />
        </main>
      )}

      {tab === "runs" && (
        <main className="panel" style={{ maxWidth: 960, margin: "16px auto" }}>
          <h1>Evaluation Runs</h1>
          {run?.available ? <>
            <h2>FinQA · Evidence retrieval</h2>
            <p>{run.questions} development questions across {run.pages} pages. Each bar shows how often the top five records contained all required evidence.</p>
            {Object.entries(run.scores).map(([name, result])=><div key={name} className="score">
              <span>{name.replace("_"," ")}</span><meter min={0} max={1} value={result.complete_at_5} />
              <strong>{(result.complete_at_5*100).toFixed(1)}% · {result.complete}/{run.questions}</strong>
            </div>)}
            <p>BM25 on supplied text and tables. These scores measure retrieval only.</p>
          </>:<p>Run <code>patram-qa evaluate</code> to generate a local FinQA report.</p>}
        </main>
      )}
    </div>
  );
}
