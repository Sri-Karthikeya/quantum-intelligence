"use client";

import { FormEvent, KeyboardEvent, useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";
import "./history.css";
import { Atom, AudioLines, ChevronDown, CircleHelp, Cpu, Menu, Plus, Send, Settings2, Sparkles, Wifi, WifiOff, X } from "lucide-react";

type Message = { role: "user" | "assistant"; content: string };
type ChatSession = { id: string; title: string; messages: Message[]; updatedAt: number };
type Status = {
  status: string; model_id?: string | null; base_model_id?: string | null;
  architecture?: string | null; runtime_device?: string | null; parameter_dtype?: string | null;
  adapter_runtime_dtype?: string | null; transformers_version?: string | null; peft_version?: string | null;
  processor_class?: string | null; tokenizer_class?: string | null;
  loaded_files?: string[]; error?: string | null; inference_test?: { status: string; output?: string };
  host_memory?: { available_bytes?: number; total_bytes?: number };
  accelerator?: { device?: string; free_bytes?: number | null; total_bytes?: number | null };
};
type HubFile = { name: string; size_bytes?: number | null };
type ModelInfo = {
  source: "live" | "cache" | "user_supplied_fallback" | "unavailable"; retrieval_error?: string | null;
  model_name?: string; repository?: string; repository_url?: string; revision?: string;
  last_modified?: string; base_model_id?: string; architecture?: string;
  adapter_config?: Record<string, unknown>; base_config?: Record<string, unknown>; repository_config?: Record<string, unknown>;
  repository_card_data?: Record<string, unknown>; base_card_data?: Record<string, unknown>;
  adapter_files?: HubFile[]; base_files?: HubFile[]; model_card?: string; model_card_error?: string | null;
  base_config_error?: string | null;
  claims?: Record<string, unknown>; checkpoint_bytes?: number | null; estimated_load_memory_bytes?: number | null;
  owner_reported_claims?: Record<string, unknown>; claims_note?: string;
};
const api = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const welcome = "Hi, I’m Quantum Intelligence. Ask me about quantum computing, circuits, algorithms, or the model’s capabilities.";
const formatBytes = (value?: number | null) => value == null ? "Not reported" : value < 1e9 ? `${(value / 1e6).toFixed(0)} MB` : `${(value / 1e9).toFixed(2)} GB`;
function readSavedChats(): ChatSession[] {
  if (typeof window === "undefined") return [];
  try { const parsed = JSON.parse(window.localStorage.getItem("qi-chat-history") || "[]"); return Array.isArray(parsed) ? parsed : []; }
  catch { return []; }
}

export default function Home() {
  const [savedChats, setSavedChats] = useState<ChatSession[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [historyReady, setHistoryReady] = useState(false);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState<Status>({ status: "checking" });
  const [metadata, setMetadata] = useState<ModelInfo | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const aborter = useRef<AbortController | null>(null);
  const activeRequest = useRef<string | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const refresh = useCallback(async () => {
    try {
      const response = await fetch(`${api}/v1/status`);
      if (!response.ok) throw new Error(`API returned ${response.status}`);
      setStatus(await response.json());
    } catch (error) {
      setStatus({ status: "offline", error: error instanceof Error ? error.message : "Local API is unavailable" });
    }
  }, []);
  const refreshMetadata = useCallback(async () => {
    try {
      const response = await fetch(`${api}/v1/model/info`);
      if (!response.ok) throw new Error(`Metadata endpoint returned ${response.status}`);
      setMetadata(await response.json());
    } catch (error) {
      setMetadata({ source: "unavailable", retrieval_error: error instanceof Error ? error.message : "Metadata request failed",
        repository: "karthikeya1212/adaption_quantum_mutation_diagnosis_q",
        repository_url: "https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q" });
    }
  }, []);
  useEffect(() => {
    const chats = readSavedChats();
    // Browser storage is the source of truth for saved chats; load it after mount to keep server rendering consistent.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setSavedChats(chats);
    setActiveChatId(chats[0]?.id || null);
    setMessages(chats[0]?.messages || []);
    setHistoryReady(true);
  }, []);
  useEffect(() => {
    // These functions start asynchronous requests; their state updates follow the network responses.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void refresh(); void refreshMetadata();
    const id = window.setInterval(() => { void refresh(); }, status.status === "loading" ? 1800 : 8000);
    return () => window.clearInterval(id);
  }, [refresh, refreshMetadata, status.status]);
  useEffect(() => {
    if (status.status !== "offline" && status.status !== "checking") {
      // This starts an asynchronous metadata request; state updates follow its response.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      void refreshMetadata();
    }
  }, [status.status, refreshMetadata]);
  useEffect(() => { listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" }); }, [messages]);
  useEffect(() => {
    if (historyReady) window.localStorage.setItem("qi-chat-history", JSON.stringify(savedChats.slice(0, 12)));
  }, [savedChats, historyReady]);
  useEffect(() => {
    if (!messages.length || !activeChatId) return;
    const firstUserMessage = messages.find(message => message.role === "user")?.content || "New conversation";
    const updated: ChatSession = { id: activeChatId, title: firstUserMessage.slice(0, 42), messages, updatedAt: Date.now() };
    const timeout = window.setTimeout(() => {
      setSavedChats(current => [updated, ...current.filter(chat => chat.id !== activeChatId)].slice(0, 12));
    }, 300);
    return () => window.clearTimeout(timeout);
  }, [messages, activeChatId]);

  async function loadModel() {
    setLoading(true); setNotice("");
    try {
      const response = await fetch(`${api}/v1/model/load`, { method: "POST" });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Model loading failed");
      setNotice("Model loaded. The short inference check passed."); await refresh(); await refreshMetadata();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not reach the local API."); await refresh();
    } finally { setLoading(false); }
  }
  async function cancelModelLoad() {
    try { await fetch(`${api}/v1/model/cancel`, { method: "POST" }); setNotice("Cancellation requested. The current download or load step may finish before it takes effect."); }
    catch { setNotice("Could not send the cancellation request."); }
  }

  async function send(event?: FormEvent, retry?: string) {
    event?.preventDefault();
    const text = (retry ?? input).trim();
    if (!text || busy) return;
    if (status.status !== "ready") { setNotice("Load the model first, then send your message."); return; }
    if (!activeChatId) setActiveChatId(crypto.randomUUID());
    const next: Message[] = [...messages, { role: "user", content: text }];
    setMessages([...next, { role: "assistant", content: "" }]); setInput(""); setBusy(true); setNotice("");
    const controller = new AbortController(); const requestId = crypto.randomUUID();
    aborter.current = controller; activeRequest.current = requestId;
    try {
      const response = await fetch(`${api}/v1/chat/completions`, { method: "POST", signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: next.slice(-24), stream: true, max_tokens: 1024, request_id: requestId }) });
      if (!response.ok) { const data = await response.json(); throw new Error(data.detail || "Request failed"); }
      if (!response.body) throw new Error("The API returned no response stream.");
      const reader = response.body.getReader(), decoder = new TextDecoder(); let buffer = "";
      while (true) {
        const { value, done } = await reader.read(); if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const frames = buffer.split("\n\n"); buffer = frames.pop() || "";
        for (const frame of frames) for (const line of frame.split("\n")) {
          if (!line.startsWith("data: ") || line === "data: [DONE]") continue;
          const data = JSON.parse(line.slice(6)); if (data.error) throw new Error(data.error.message);
          const token = data.choices?.[0]?.delta?.content || "";
          if (token) setMessages(current => current.map((message, index) => index === current.length - 1
            ? { ...message, content: message.content + token } : message));
        }
      }
    } catch (error) {
      if (!(error instanceof DOMException && error.name === "AbortError")) setNotice(error instanceof Error ? error.message : "Generation failed.");
    } finally { setBusy(false); aborter.current = null; activeRequest.current = null; void refresh(); }
  }
  async function stop() {
    const requestId = activeRequest.current;
    if (requestId) await fetch(`${api}/v1/chat/stop`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: requestId }) }).catch(() => null);
    aborter.current?.abort(); setBusy(false);
  }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void send(); }
  }
  function newChat() { if (busy) void stop(); setActiveChatId(null); setMessages([]); setInput(""); setNotice(""); }
  function openChat(chat: ChatSession) { if (busy) void stop(); setActiveChatId(chat.id); setMessages(chat.messages); setNotice(""); }

  const ready = status.status === "ready";
  const adapterConfig = metadata?.adapter_config || {};
  const claims = metadata?.claims || metadata?.owner_reported_claims || {};
  const baseConfig = metadata?.base_config || {};
  const repositoryConfig = metadata?.repository_config || {};
  const architecture = (repositoryConfig.architectures as string[] | undefined)?.[0] ||
    (baseConfig.architectures as string[] | undefined)?.[0] || metadata?.architecture || status.architecture;
  const targetModules = Array.isArray(adapterConfig.target_modules) ? adapterConfig.target_modules.map(String).join(", ") : "Not retrieved";
  const excludedModules = Array.isArray(adapterConfig.exclude_modules) ? adapterConfig.exclude_modules.map(String) : [];
  const visualExcludedCount = excludedModules.filter(path => /visual|vision/i.test(path)).length;
  const repoLicense = (metadata?.repository_card_data?.license as string | undefined) || claims.repository_license || "Unknown";
  const files = metadata?.adapter_files || [];
  const adapterWeight = files.find(file => file.name.includes("adapter_model") && file.name.endsWith(".safetensors"));
  const sourceLabel = metadata?.source === "live" ? "Live Hugging Face metadata" : metadata?.source === "cache" ? "Cached metadata" : metadata?.source === "unavailable" ? "Metadata unavailable" : "Project owner supplied values";

  return <main className="shell">
    <aside className="sidebar">
      <a className="brand" href="#"><span className="brand-mark"><Atom size={21}/></span><span>Quantum<span className="brand-light"> Intelligence</span></span></a>
      <button className="new-chat" onClick={newChat}><Plus size={17}/> New chat <span>Ctrl K</span></button>
      <div className="side-label">WORKSPACE</div>
      <button className="side-item active"><Sparkles size={16}/> Assistant</button>
      <button className="side-item" onClick={() => setMenu(!menu)}><Settings2 size={16}/> Settings <ChevronDown size={14} className="push"/></button>
      {menu && <div className="settings-pop"><p>Adapter</p><small>{metadata?.repository || "Configured in backend"}</small><p>Base model</p><small>{metadata?.base_model_id || "Read from adapter config"}</small><p>Local API</p><small>{api}</small></div>}
      <button className="side-item model-info-button" onClick={() => setDetailsOpen(true)}><Cpu size={16}/> Model information</button>
      {savedChats.length > 0 && <><div className="side-label recent-label">RECENT CHATS</div>{savedChats.slice(0, 6).map(chat => <button key={chat.id} className={`history-item ${activeChatId === chat.id ? "selected" : ""}`} onClick={() => openChat(chat)} title={chat.title}>{chat.title}</button>)}</>}
      <div className="sidebar-bottom">
        <div className="local-card"><div className="local-title"><span className={`dot ${ready ? "green" : ""}`}></span> Local inference</div>
          <div className="local-sub">{ready ? `Ready · ${status.runtime_device || "device unknown"}` : status.status === "offline" ? "API is not connected" : status.status === "loading" ? "Loading model files…" : "Model is not loaded"}</div>
          {status.status === "loading" ? <button className="load-small cancel-small" onClick={cancelModelLoad}>Request cancel</button> :
            <button className="load-small" disabled={loading || ready || status.status === "offline"} onClick={loadModel}>{loading ? "Loading…" : ready ? "Ready" : "Load model"}</button>}
        </div>
        <div className="user-row"><div className="avatar">QI</div><div><b>Quantum Intelligence</b><small>Local workspace</small></div><Menu size={17} className="push muted"/></div>
      </div>
    </aside>

    <section className="main-panel">
      <header className="topbar"><div className="top-left"><span className="top-title">Assistant</span><span className="slash">/</span><span className="muted">New conversation</span></div>
        <div className="top-right"><button className="connection" onClick={() => setDetailsOpen(true)}>{status.status === "offline" ? <WifiOff size={14}/> : <Wifi size={14}/>} {status.status === "offline" ? "API offline" : status.status === "checking" ? "Checking API" : "Backend connected"}</button><button className="help" title="Model details and verification" onClick={() => setDetailsOpen(true)}><CircleHelp size={18}/></button></div>
      </header>
      <div className="conversation" ref={listRef}>
        {messages.length === 0 ? <div className="welcome"><div className="hero-icon"><Atom size={29}/></div>
          <div className="eyebrow">QUANTUM COMPUTING, MADE CONVERSATIONAL</div><h1>Explore the quantum world.</h1>
          <p className="welcome-copy">{welcome}</p>
          <div className="suggestions">{["Explain quantum entanglement", "What is a variational circuit?", "Compare Qiskit and Cirq"].map((suggestion, index) => <button key={suggestion} onClick={() => setInput(suggestion)}><span>{["◈", "⌘", "⟷"][index]}</span>{suggestion}<span className="arrow">↗</span></button>)}</div>
          <div className="setup-note"><Cpu size={16}/><span>{ready ? "The local model is ready." : status.status === "offline" ? "Start the API to inspect metadata and load the model." : "Load your adapter to begin."}</span>
            {!ready && <button onClick={loadModel} disabled={loading || status.status === "offline"}>{loading ? "Loading…" : "Load model"}<span>→</span></button>}
          </div>
          <div className="medical-note">Experimental research model. Not clinically validated and not for medical diagnosis.</div>
        </div> : <div className="messages">{messages.map((message, index) => <article className={`message ${message.role}`} key={index}>
          <div className="message-avatar">{message.role === "assistant" ? <Atom size={17}/> : "Y"}</div><div className="message-content"><div className="message-name">{message.role === "assistant" ? "Quantum Intelligence" : "You"}</div>
            {message.role === "assistant" ? <div className="markdown"><ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex, rehypeHighlight]}>{message.content || (busy && index === messages.length - 1 ? "▍" : "")}</ReactMarkdown></div> : <p>{message.content}</p>}
          </div></article>)}</div>}
      </div>
      <div className="composer-wrap"><div className="composer-box"><textarea value={input} onChange={event => setInput(event.target.value)} onKeyDown={keyDown}
          placeholder={ready ? "Message Quantum Intelligence…" : "Load the model to start a conversation…"} rows={1} disabled={!ready || busy}/>
        <div className="composer-tools"><button className="tool-button" title="More options"><Plus size={17}/></button><div className="tool-right">
          <button className="model-chip" onClick={() => setDetailsOpen(true)}><span className={`dot ${ready ? "green" : ""}`}></span>{ready ? "Model ready" : "Local model"}</button>
          <button className="voice" title="Voice input is not configured"><AudioLines size={17}/></button>
          {busy ? <button className="send-button stop" onClick={() => void stop()} title="Stop"><span>■</span></button> : <button className="send-button" disabled={!ready || !input.trim()} onClick={() => void send()} title="Send"><Send size={16}/></button>}
        </div></div></div>
        <div className="disclaimer">Quantum Intelligence can make mistakes. Verify important technical details. <span>·</span> Runs locally on your configured hardware.</div>
        {notice && <div className="notice" role="status">{notice}</div>}
      </div>
      <footer className="footer"><span>QUANTUM INTELLIGENCE <i>·</i> LOCAL INFERENCE</span><span>{status.runtime_device ? `${status.runtime_device} · ${status.parameter_dtype || "dtype unknown"}` : "Adapter architecture is inspected on load"}</span></footer>
    </section>

    {detailsOpen && <div className="overlay" onMouseDown={event => { if (event.target === event.currentTarget) setDetailsOpen(false); }}>
      <section className="details-panel" role="dialog" aria-modal="true" aria-labelledby="details-title">
        <header className="details-header"><div><span className="eyebrow">MODEL INSPECTOR</span><h2 id="details-title">Model information</h2></div><button className="close-button" onClick={() => setDetailsOpen(false)} aria-label="Close"><X size={18}/></button></header>
        <div className="details-scroll">
          <div className={`source-badge ${metadata?.source === "live" ? "verified" : "pending"}`}><span className="dot"></span>{sourceLabel}</div>
          <section className="info-section"><h3>Repository</h3><InfoRow label="Model name" value={metadata?.model_name || metadata?.repository?.split("/").at(-1) || "Not retrieved"}/><a className="repo-link" href={metadata?.repository_url || "https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q"} target="_blank" rel="noreferrer">{metadata?.repository || "karthikeya1212/adaption_quantum_mutation_diagnosis_q"} ↗</a>
            <InfoRow label="Repository revision" value={metadata?.revision || "Not retrieved"}/><InfoRow label="Last modified" value={metadata?.last_modified || "Not retrieved"}/>
            <InfoRow label="Repository license metadata" value={`${String(repoLicense)} · license terms not independently cleared`}/>
            <InfoRow label="Repository architecture" value={String(architecture || "Not retrieved")}/>
            <InfoRow label="Repository model type" value={String(repositoryConfig.model_type || baseConfig.model_type || "Not retrieved")}/>
          </section>
          <section className="info-section"><h3>Adapter configuration</h3><InfoRow label="Base model" value={metadata?.base_model_id || String(adapterConfig.base_model_name_or_path || "Not retrieved")}/>
            <InfoRow label="PEFT / task" value={`${String(adapterConfig.peft_type || "Not retrieved")} / ${String(adapterConfig.task_type || "Not retrieved")}`}/>
            <InfoRow label="LoRA rank · alpha · dropout" value={`${String(adapterConfig.r ?? "Not retrieved")} · ${String(adapterConfig.lora_alpha ?? "Not retrieved")} · ${String(adapterConfig.lora_dropout ?? "Not retrieved")}`}/>
            <InfoRow label="LoRA target modules" value={targetModules}/>
            <InfoRow label="Excluded paths" value={`${excludedModules.length || "Not retrieved"}${excludedModules.length ? ` total; ${visualExcludedCount} vision/visual paths` : ""}`}/>
            <InfoRow label="Training method / epochs / learning rate" value={`${String(claims.training_method || "Not retrieved")} / ${String(claims.training_epochs ?? "Not retrieved")} / ${String(claims.learning_rate ?? "Not retrieved")}`}/>
            <InfoRow label="Training precision" value={String(claims.training_precision || "Not reported")}/>
            <InfoRow label="Training dataset rows" value={claims.training_dataset_rows ? Number(claims.training_dataset_rows).toLocaleString() : "Not retrieved"}/>
            <InfoRow label="Training dataset names" value={String(claims.training_dataset_names || "Not reported")}/>
            <InfoRow label="Saved adapter" value={adapterWeight ? `${adapterWeight.name} · ${formatBytes(adapterWeight.size_bytes)}` : `${String(claims.adapter_file || "Not retrieved")} · ${formatBytes(Number(claims.adapter_size_bytes || claims.adapter_size_bytes_approx || 0) || null)}`}/>
            <InfoRow label="Saved adapter precision" value={String(claims.adapter_precision || "Not retrieved")}/>
            <InfoRow label="Reported science win rate" value={`${String(claims.science_win_rate || "Not retrieved")} · model-card claim, not guaranteed performance`}/>
            <InfoRow label="Estimated checkpoint / load memory" value={`${formatBytes(metadata?.checkpoint_bytes)} / ${formatBytes(metadata?.estimated_load_memory_bytes)} (rough metadata estimate)`}/>
            {metadata?.claims_note && <p className="section-note">{metadata.claims_note}</p>}
          </section>
          <section className="info-section"><h3>Runtime verification</h3><InfoRow label="Loading status" value={status.status}/>
            <InfoRow label="Runtime architecture" value={status.architecture || "Not runtime-verified"}/>
            <InfoRow label="Runtime device and dtype" value={status.runtime_device ? `${status.runtime_device} · ${status.parameter_dtype || "dtype unknown"}` : "No successful model load yet"}/>
            <InfoRow label="Runtime adapter dtype" value={status.adapter_runtime_dtype || "Not runtime-verified"}/>
            <InfoRow label="Runtime processor / tokenizer" value={status.processor_class ? `${status.processor_class} / ${status.tokenizer_class}` : "Not runtime-verified"}/>
            <InfoRow label="Transformers / PEFT versions" value={status.transformers_version ? `${status.transformers_version} / ${status.peft_version}` : "Not runtime-verified"}/>
            <InfoRow label="Inference smoke check" value={status.inference_test?.status || "Not run"}/>
            <InfoRow label="Host RAM available / total" value={status.host_memory ? `${formatBytes(status.host_memory.available_bytes)} / ${formatBytes(status.host_memory.total_bytes)}` : "Not available"}/>
            <InfoRow label="Accelerator memory free / total" value={status.accelerator?.total_bytes ? `${formatBytes(status.accelerator.free_bytes)} / ${formatBytes(status.accelerator.total_bytes)} (${status.accelerator.device})` : status.accelerator?.device || "Not available"}/>
            <InfoRow label="Loaded weight files" value={status.loaded_files?.length ? `${status.loaded_files.length} files (expand below)` : "None confirmed loaded"}/>
            {status.loaded_files?.map(file => <div className="file-line" key={file}>{file}</div>)}
            {status.error && <div className="error-box">{status.error}</div>}
          </section>
          <section className="info-section"><h3>Repository files (metadata only)</h3><p className="section-note">Listing files does not download model weights. Weights download only after you click Load model.</p>
            {files.length ? files.map(file => <div className="file-row" key={file.name}><span>{file.name}</span><small>{formatBytes(file.size_bytes)}</small></div>) : <p className="section-note">No live repository listing available.</p>}
            {(metadata?.base_files || []).map(file => <div className="file-row" key={`base-${file.name}`}><span>Base · {file.name}</span><small>{formatBytes(file.size_bytes)}</small></div>)}
          </section>
          <div className="medical-warning"><b>Research use only.</b> The repository name does not establish clinical validity. This model is not a validated medical diagnostic system. The reported 33% science win rate is a model-card claim and is not a guaranteed result.</div>
          {metadata?.model_card && <details className="card-text"><summary>Retrieved model card</summary><pre>{metadata.model_card}</pre></details>}
          {metadata?.retrieval_error && <div className="error-box"><b>Hugging Face retrieval error</b><br/>{metadata.retrieval_error}</div>}
          {metadata?.base_config_error && <div className="error-box">{metadata.base_config_error}</div>}
          {metadata?.model_card_error && <p className="section-note">{metadata.model_card_error}</p>}
        </div>
        <footer className="details-footer"><button className="load-small" disabled={loading || ready || status.status === "offline"} onClick={loadModel}>{loading ? "Loading…" : ready ? "Model ready" : "Load model weights"}</button>{status.status === "loading" && <button className="text-action" onClick={cancelModelLoad}>Request cancellation</button>}</footer>
      </section>
    </div>}
  </main>;
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return <div className="info-row"><span>{label}</span><b>{value}</b></div>;
}
