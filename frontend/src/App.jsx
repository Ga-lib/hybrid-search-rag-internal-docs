import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, ArrowDown, ArrowUpRight, BookOpen, Check, CheckCircle2, ChevronDown,
  CircleHelp, Clock3, Command, FileText, Files, Fingerprint, FolderOpen, Gauge,
  KeyRound, Layers3, LockKeyhole, LogOut, MessageSquareText, MoreHorizontal,
  Plus, RefreshCw, Search, Send, Shield, ShieldCheck, Sparkles, Trash2, UploadCloud,
  X, Zap
} from "lucide-react";

const API = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const formatBytes = n => n < 1024 ? n + " B" : n < 1048576 ? (n/1024).toFixed(1)+" KB" : (n/1048576).toFixed(1)+" MB";

function App() {
  const [apiKey,setApiKey] = useState(() => sessionStorage.getItem("rag_api_key") || (import.meta.env.VITE_DEMO_MODE !== "false" ? "local-demo-key" : ""));
  const [keyInput,setKeyInput] = useState("");
  const [connected,setConnected] = useState(false);
  const [health,setHealth] = useState("checking");
  const [docs,setDocs] = useState([]);
  const [loadingDocs,setLoadingDocs] = useState(false);
  const [uploading,setUploading] = useState(false);
  const [dragging,setDragging] = useState(false);
  const [search,setSearch] = useState("");
  const [question,setQuestion] = useState("");
  const [messages,setMessages] = useState([]);
  const [asking,setAsking] = useState(false);
  const [activeNav,setActiveNav] = useState("Overview");
  const [notice,setNotice] = useState("");
  const [showKey,setShowKey] = useState(false);
  const fileRef = useRef(null);
  const chatEnd = useRef(null);

  const authHeaders = useMemo(() => ({ "X-API-Key": apiKey }), [apiKey]);
  const request = useCallback(async (path, options={}) => {
    const response = await fetch(API+path,{...options,headers:{...authHeaders,...options.headers}});
    if (!response.ok) {
      let detail = "Request failed ("+response.status+")";
      try { const body=await response.json(); detail=body.detail || detail; } catch {}
      throw new Error(detail);
    }
    return response.json();
  },[authHeaders]);

  const refresh = useCallback(async () => {
    if (!apiKey) return;
    setLoadingDocs(true);
    try {
      const [h,d] = await Promise.all([fetch(API+"/health").then(r=>r.json()),request("/documents")]);
      setHealth(h.mode === "demo" ? "demo" : h.status === "ok" && h.providers_configured ? "online" : "needs-setup");
      setConnected(true);
      setDocs(d.documents || []);
    } catch (e) {
      setConnected(false); setHealth("offline"); setNotice(e.message);
    } finally { setLoadingDocs(false); }
  },[apiKey,request]);

  useEffect(() => { if(apiKey) refresh(); },[apiKey,refresh]);
  useEffect(() => { chatEnd.current?.scrollIntoView({behavior:"smooth"}); },[messages,asking]);

  const connect = async e => {
    e.preventDefault();
    const candidate=keyInput.trim();
    if(!candidate) return;
    try {
      const r=await fetch(API+"/auth/check",{headers:{"X-API-Key":candidate}});
      if(r.status===401 || r.status===503) throw new Error("That API key was rejected. Check your backend configuration.");
      if(!r.ok) throw new Error("Could not connect to the API.");
      sessionStorage.setItem("rag_api_key",candidate); setApiKey(candidate); setKeyInput(""); setNotice("");
    } catch(err) { setNotice(err.message); }
  };
  const disconnect = () => { sessionStorage.removeItem("rag_api_key"); setApiKey(""); setConnected(false); setDocs([]); setMessages([]); };

  const uploadFiles = async list => {
    const files=Array.from(list || []);
    if(!files.length) return;
    setUploading(true); setNotice("");
    for(const file of files) {
      const ext=file.name.split(".").pop().toLowerCase();
      if(!["pdf","docx","md","txt"].includes(ext)) { setNotice(file.name+": unsupported file type."); continue; }
      if(file.size>20*1024*1024) { setNotice(file.name+": exceeds the 20 MB limit."); continue; }
      const form=new FormData(); form.append("file",file);
      try { await request("/documents",{method:"POST",body:form}); setNotice(file.name+" indexed successfully."); }
      catch(err) { setNotice(file.name+": "+err.message); }
    }
    await refresh(); setUploading(false);
    if(fileRef.current) fileRef.current.value="";
  };

  const deleteDoc = async doc => {
    if(!window.confirm("Delete "+doc.filename+" and its indexed chunks?")) return;
    try { await request("/documents/"+encodeURIComponent(doc.source_id),{method:"DELETE"}); setNotice("Document removed."); await refresh(); }
    catch(err) { setNotice(err.message); }
  };

  const ask = async e => {
    e?.preventDefault();
    const q=question.trim(); if(!q || asking) return;
    setQuestion(""); setMessages(prev=>[...prev,{role:"user",text:q}]); setAsking(true);
    try {
      const result=await request("/query",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:q,top_k:5})});
      setMessages(prev=>[...prev,{role:"assistant",text:result.answer,segments:result.segments || [],sources:result.sources || [],retrieval:result.retrieval,verified:result.verified}]);
    } catch(err) { setMessages(prev=>[...prev,{role:"assistant",text:"I couldn't complete that request: "+err.message,sources:[],segments:[],verified:false}]); }
    finally { setAsking(false); }
  };

  const filteredDocs=docs.filter(d=>d.filename.toLowerCase().includes(search.toLowerCase()));
  const stats={documents:docs.length,chunks:"—",queries:messages.filter(m=>m.role==="user").length};
  const nav=[{label:"Workspace",items:[["Overview",Gauge],["Documents",Files],["Ask your knowledge base",MessageSquareText]]},{label:"System",items:[["Security",ShieldCheck],["Settings",Command]]}];

  if(!apiKey) return <div className="login-shell"><div className="login-glow"/><div className="login-card"><div className="brand-mark"><Layers3 size={22}/></div><div className="eyebrow">PRIVATE KNOWLEDGE WORKSPACE</div><h1>Your documents.<br/><span>Your answers.</span></h1><p className="muted">Connect to your private RAG API to search internal knowledge with traceable evidence.</p><form onSubmit={connect} className="key-form"><label>API access key</label><div className="key-input"><KeyRound size={17}/><input type={showKey?"text":"password"} value={keyInput} onChange={e=>setKeyInput(e.target.value)} placeholder="Paste your API key" autoComplete="off"/><button type="button" className="icon-button" onClick={()=>setShowKey(!showKey)}>{showKey?"Hide":"Show"}</button></div><button className="primary-btn full" type="submit">Connect workspace <ArrowUpRight size={16}/></button></form>{notice&&<div className="notice error">{notice}</div>}<div className="login-foot"><LockKeyhole size={14}/> Key stays in this browser tab session. It is not sent to any third party.</div><div className="api-hint">API endpoint <code>{API}</code></div></div></div>;

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Layers3 size={19}/></div><div><b>index<span>.</span></b><small>KNOWLEDGE SYSTEM</small></div></div>
      <div className="workspace-switch"><div className="workspace-icon">W</div><div><b>Workspace</b><small>Private collection</small></div><ChevronDown size={15}/></div>
      {nav.map(group=><div className="nav-group" key={group.label}><div className="nav-label">{group.label}</div>{group.items.map(([label,Icon])=><button key={label} className={"nav-item "+(activeNav===label?"active":"")} onClick={()=>setActiveNav(label)}><Icon size={17}/>{label}{label==="Documents"&&<span className="nav-count">{docs.length}</span>}</button>)}</div>)}
      <div className="sidebar-bottom"><div className="secure-card"><div className="secure-icon"><ShieldCheck size={17}/></div><b>Private by design</b><p>Evidence is retrieved from your indexed sources, not the open web.</p><span><i/> API connection active</span></div><button className="nav-item logout" onClick={disconnect}><LogOut size={16}/> Disconnect</button><div className="profile"><div className="avatar">W</div><div><b>Workspace owner</b><small>API key authenticated</small></div><MoreHorizontal size={17}/></div></div>
    </aside>

    <main className="main">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>{activeNav}</b></div><div className="top-actions"><div className={"connection "+(health==="online"?"":"warn")}><i/>{health==="demo"?"Local demo · no API keys needed":health==="online"?"All systems operational":health==="needs-setup"?"Provider setup needed":"API unavailable"}</div><button className="icon-button" title="Refresh data" onClick={refresh}><RefreshCw size={16}/></button><div className="avatar small">W</div></div></header>
      <div className="content">
        {notice&&<div className="notice"><span>{notice}</span><button onClick={()=>setNotice("")}><X size={15}/></button></div>}
        {activeNav==="Overview"&&<><div className="page-heading"><div><div className="eyebrow">YOUR PRIVATE KNOWLEDGE LAYER</div><h1>Good to see you.</h1><p>Bring your documents together. Get answers you can actually trace.</p></div><button className="primary-btn" onClick={()=>fileRef.current?.click()}><Plus size={17}/> Add documents</button></div>
          <div className="hero-panel"><div className="hero-copy"><div className="hero-kicker"><Sparkles size={14}/> HYBRID SEARCH ENGINE</div><h2>Find the signal<br/>inside your <em>knowledge.</em></h2><p>Local TF-IDF meets exact keyword search in demo mode. Live mode adds Gemini embeddings and Pinecone. Every answer includes source evidence.</p><button className="hero-cta" onClick={()=>setActiveNav("Ask your knowledge base")}>Ask your documents <ArrowUpRight size={16}/></button></div><div className="hero-visual"><div className="orb orb-one"/><div className="orb orb-two"/><div className="visual-core"><Layers3 size={29}/></div><div className="float-chip chip-a"><Search size={13}/> Semantic</div><div className="float-chip chip-b"><Command size={13}/> BM25</div><div className="float-chip chip-c"><ShieldCheck size={13}/> Verified</div><div className="orbit orbit-a"/><div className="orbit orbit-b"/></div></div>
          <div className="stats-grid"><Stat icon={Files} label="Indexed documents" value={stats.documents} sub="Available in your workspace"/><Stat icon={Layers3} label="Search pipeline" value="Hybrid" sub={health==="demo"?"Local TF-IDF + BM25 + RRF":"Dense + BM25 + RRF"}/><Stat icon={MessageSquareText} label="Questions asked" value={stats.queries} sub="This browser session"/><Stat icon={ShieldCheck} label="Evidence checks" value="On" sub="Claim-level verification"/></div>
          <div className="section-head"><div><h3>Knowledge library</h3><p>Your indexed source documents</p></div><button className="text-btn" onClick={()=>setActiveNav("Documents")}>View library <ArrowUpRight size={14}/></button></div>
          <DocumentPanel docs={docs.slice(0,4)} loading={loadingDocs} onDelete={deleteDoc} emptyAction={()=>fileRef.current?.click()}/>
        </>}
        {activeNav==="Documents"&&<><div className="page-heading"><div><div className="eyebrow">SOURCE MANAGEMENT</div><h1>Documents</h1><p>Manage the files powering your knowledge base.</p></div><button className="primary-btn" onClick={()=>fileRef.current?.click()}><Plus size={17}/> Upload files</button></div>
          <div className={"dropzone "+(dragging?"dragging":"")} onDragOver={e=>{e.preventDefault();setDragging(true)}} onDragLeave={()=>setDragging(false)} onDrop={e=>{e.preventDefault();setDragging(false);uploadFiles(e.dataTransfer.files)}} onClick={()=>fileRef.current?.click()}><div className="upload-icon"><UploadCloud size={22}/></div><b>{uploading?"Indexing your documents…":"Drop files here, or browse"}</b><p>PDF, DOCX, Markdown or TXT · Maximum 20 MB per file</p><span className="upload-status">{uploading?<><span className="spinner"/> Processing and embedding</>:"Files are chunked and indexed locally; live mode adds provider embeddings"}</span></div>
          <div className="library-toolbar"><div><h3>All documents <span className="count-pill">{docs.length}</span></h3><p>Searchable source material</p></div><div className="searchbox"><Search size={16}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search documents"/></div></div>
          <DocumentPanel docs={filteredDocs} loading={loadingDocs} onDelete={deleteDoc} emptyAction={()=>fileRef.current?.click()}/>
        </>}
        {activeNav==="Ask your knowledge base"&&<div className="chat-page"><div className="chat-heading"><div className="eyebrow">ASK YOUR KNOWLEDGE BASE</div><h1>Answers with receipts.</h1><p>Ask a question. See exactly which passages support the answer.</p><div className="pipeline-pills"><span><Zap size={13}/> Hybrid retrieval</span><span><Activity size={13}/> {health==="demo"?"Local rerank":"Cohere rerank"}</span><span><ShieldCheck size={13}/> Evidence verified</span></div></div>
          <div className="chat-window"><div className="chat-messages">{messages.length===0?<div className="chat-empty"><div className="empty-orb"><MessageSquareText size={25}/></div><h3>What would you like to know?</h3><p>Ask about policies, procedures, contracts, or anything in your indexed documents.</p><div className="suggestions">{["What policies are covered in my documents?","Summarize the key requirements.","What does the security policy say about access?"].map(q=><button key={q} onClick={()=>setQuestion(q)}>{q}<ArrowUpRight size={14}/></button>)}</div></div>:messages.map((m,i)=><div className={"message "+m.role} key={i}><div className="message-avatar">{m.role==="assistant"?<Layers3 size={16}/>: "W"}</div><div className="message-body"><div className="message-meta">{m.role==="assistant"?"INDEX ASSISTANT":"YOU"} {m.role==="assistant"&&m.verified&&<span className="verified-tag"><CheckCircle2 size={12}/> Evidence checked</span>}</div><div className="message-text">{m.text}</div>{m.sources?.length>0&&<div className="source-list"><div className="source-title"><BookOpen size={14}/> SOURCES USED <span>{m.sources.length}</span></div>{m.sources.map(s=><details className="source-card" key={s.citation_id}><summary><span className="source-id">{s.citation_id}</span><span className="source-name">{s.filename}</span><span className="source-chunk">Chunk {s.chunk_id+1}</span><ChevronDown size={14}/></summary><p>{s.text}</p></details>)}</div>}{m.retrieval&&<div className="retrieval-meta">Retrieved {m.retrieval.dense} semantic · {m.retrieval.bm25} keyword · {m.retrieval.reranked} reranked</div>}</div></div>)}
            {asking&&<div className="message assistant"><div className="message-avatar"><Layers3 size={16}/></div><div className="message-body"><div className="message-meta">INDEX ASSISTANT</div><div className="thinking"><i/><i/><i/> Searching, reranking and checking evidence…</div></div></div>}<div ref={chatEnd}/></div>
            <form className="chat-composer" onSubmit={ask}><textarea value={question} onChange={e=>setQuestion(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();ask(e)}}} placeholder="Ask anything about your documents…" rows={2}/><div className="composer-bottom"><span><LockKeyhole size={12}/> Answers grounded in your indexed sources</span><button className="send-btn" disabled={!question.trim()||asking}><Send size={16}/> Send</button></div></form></div>
        </div>}
        {activeNav==="Security"&&<><div className="page-heading"><div><div className="eyebrow">TRUST & PROTECTION</div><h1>Security posture</h1><p>Understand the controls protecting this workspace.</p></div><div className="security-score"><ShieldCheck size={18}/> API key connected</div></div><div className="security-grid"><SecurityItem icon={KeyRound} title="API key authentication" status="Active" detail="Protected endpoints require X-API-Key. Your key is held in session storage for this browser tab."/><SecurityItem icon={LockKeyhole} title="Transport encryption" status="Verify deployment" detail="Use HTTPS for the frontend and backend. Configure TLS at your hosting edge."/><SecurityItem icon={Fingerprint} title="Tenant isolation" status="Single workspace" detail="This starter uses one shared corpus and one workspace key. It is not yet a multi-tenant system."/><SecurityItem icon={Shield} title="Prompt injection defenses" status="Partial" detail="Retrieved text is treated as untrusted evidence. Add ingestion scanning, adversarial tests and strict access controls before production."/><SecurityItem icon={Files} title="Upload validation" status="Basic" detail="Extension and size checks are present. Backend content-signature validation and malware scanning are required for production."/><SecurityItem icon={Activity} title="Rate limiting & audit logs" status="Not configured" detail="Configure shared rate limits, quotas, audit trails and alerting at the API gateway." /></div><div className="security-note"><Shield size={18}/><div><b>Do not upload sensitive documents yet</b><p>Before production, complete the security checklist in the repository. A shared API key is suitable only for a controlled single-operator prototype.</p></div></div></>}
        {activeNav==="Settings"&&<><div className="page-heading"><div><div className="eyebrow">WORKSPACE CONFIGURATION</div><h1>Settings</h1><p>Connection and environment details.</p></div></div><div className="settings-card"><div className="settings-row"><div><b>API endpoint</b><p>Backend base URL used by this dashboard</p></div><code>{API}</code></div><div className="settings-row"><div><b>Session authentication</b><p>API key is stored in sessionStorage and cleared when disconnected.</p></div><span className="status-live">{health==="demo"?"Local demo":"Connected"}</span></div><div className="settings-row"><div><b>Default retrieval depth</b><p>Top five reranked chunks per question</p></div><span>5 chunks</span></div><button className="danger-btn" onClick={disconnect}><LogOut size={15}/> Disconnect and clear session</button></div></>}
      </div>
    </main>
    <input ref={fileRef} type="file" multiple accept=".pdf,.docx,.md,.txt" hidden onChange={e=>uploadFiles(e.target.files)}/>
  </div>;
}

function Stat({icon:Icon,label,value,sub}) { return <div className="stat-card"><div className="stat-top"><span>{label}</span><Icon size={17}/></div><strong>{value}</strong><small>{sub}</small></div>; }
function DocumentPanel({docs,loading,onDelete,emptyAction}) {
  if(loading) return <div className="empty-panel"><span className="spinner"/> Loading documents…</div>;
  if(!docs.length) return <div className="empty-panel"><div className="empty-icon"><FolderOpen size={22}/></div><b>No documents indexed yet</b><p>Upload your first document to start building your searchable knowledge base.</p><button className="secondary-btn" onClick={emptyAction}><Plus size={15}/> Add your first document</button></div>;
  return <div className="doc-table"><div className="doc-table-head"><span>DOCUMENT</span><span>STATUS</span><span>IDENTIFIER</span><span/></div>{docs.map(d=><div className="doc-row" key={d.source_id}><div className="doc-name"><div className="file-icon"><FileText size={18}/></div><div><b>{d.filename}</b><small>Indexed source document</small></div></div><span className="indexed"><i/> Indexed</span><code>{d.source_id.slice(0,8)}…</code><button className="icon-button delete-btn" title="Delete document" onClick={()=>onDelete(d)}><Trash2 size={15}/></button></div>)}</div>;
}
function SecurityItem({icon:Icon,title,status,detail}) { return <div className="security-item"><div className="security-item-icon"><Icon size={18}/></div><div className="security-item-content"><div className="security-item-head"><b>{title}</b><span>{status}</span></div><p>{detail}</p></div></div>; }

export default App;
