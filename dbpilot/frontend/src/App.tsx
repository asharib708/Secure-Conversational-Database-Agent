import { Database, History, Loader2, MessageSquare, Menu, Moon, Network, Plus, Send, Sun, Trash2, X, Plug, SquarePen } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import ConnectionModal from "./components/ConnectionModal";
import HistoryPanel from "./components/HistoryPanel";
import ResultCard from "./components/ResultCard";
import SchemaExplorer from "./components/SchemaExplorer";
import type { ChatResponse, Conn, HistoryItem, Schema } from "./types";

type Msg = { q: string; r?: ChatResponse; pending?: boolean };
type Tab = "chat" | "schema" | "history";

export default function App() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const [conns, setConns] = useState<Conn[]>([]);
  const [active, setActive] = useState<number | null>(null);
  const [tab, setTab] = useState<Tab>("chat");
  const [schema, setSchema] = useState<Schema | null>(null);
  const [schemaLoading, setSchemaLoading] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [conv, setConv] = useState<string | undefined>();
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [modal, setModal] = useState(false);
  const [menu, setMenu] = useState(false);
  const [llmOk, setLlmOk] = useState(true);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => { document.documentElement.classList.toggle("dark", dark); localStorage.setItem("theme", dark ? "dark" : "light"); }, [dark]);
  useEffect(() => {
    api.health().then((h) => setLlmOk(h.llm_configured)).catch(() => setError("Cannot reach the backend. Start it with: uvicorn app.main:app --port 8000"));
    api.connections().then((c) => { setConns(c); const saved = Number(localStorage.getItem("active")); setActive(c.find((x) => x.id === saved)?.id ?? c[0]?.id ?? null); }).catch(() => undefined);
  }, []);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs]);

  const loadSchema = useCallback(async (id: number, refresh = false) => {
    setSchemaLoading(true);
    try { setSchema(await api.schema(id, refresh)); setError(""); } catch (e) { setSchema(null); setError((e as Error).message); }
    setSchemaLoading(false);
  }, []);
  const loadHistory = useCallback((id: number) => api.history(id).then(setHistory).catch(() => undefined), []);
  const openConversation = useCallback(async (cid: string) => {
    const rs = await api.conversation(cid);
    setConv(cid); setMsgs(rs.map((r) => ({ q: r.question, r })));
  }, []);

  useEffect(() => {
    if (active === null) return;
    localStorage.setItem("active", String(active));
    setMsgs([]); setConv(undefined); setSchema(null);
    loadSchema(active); loadHistory(active);
    const saved = localStorage.getItem(`conv:${active}`);
    if (saved) openConversation(saved).catch(() => localStorage.removeItem(`conv:${active}`));
  }, [active, loadSchema, loadHistory, openConversation]);

  const ask = async (question: string) => {
    if (!question.trim() || active === null || busy) return;
    setTab("chat"); setInput(""); setBusy(true);
    setMsgs((m) => [...m, { q: question, pending: true }]);
    try {
      const r = await api.chat({ connection_id: active, question, conversation_id: conv });
      setConv(r.conversation_id); localStorage.setItem(`conv:${active}`, r.conversation_id);
      setMsgs((m) => [...m.slice(0, -1), { q: question, r }]);
      loadHistory(active);
    } catch (e) {
      setMsgs((m) => [...m.slice(0, -1), { q: question, r: { id: null, conversation_id: conv ?? "", question, status: "error", message: (e as Error).message, sql: null, result: null, insights: "", chart: null, trace: [] } }]);
    }
    setBusy(false);
  };
  const newChat = () => { setMsgs([]); setConv(undefined); if (active !== null) localStorage.removeItem(`conv:${active}`); setTab("chat"); };
  const removeConn = async (c: Conn) => {
    if (!confirm(`Remove connection "${c.name}" and its history?`)) return;
    await api.deleteConnection(c.id);
    const rest = conns.filter((x) => x.id !== c.id); setConns(rest);
    if (active === c.id) setActive(rest[0]?.id ?? null);
  };

  const cur = conns.find((c) => c.id === active);
  const suggestions = schema?.tables.some((t) => t.name === "orders") && schema.tables.some((t) => t.name === "products")
    ? ["What are the top 5 products by revenue?", "Show monthly revenue for 2026", "Which customer segment spends the most on average?", "What is the average rating per product category?"]
    : (schema?.tables.slice(0, 4).map((t) => `Give me an overview of the ${t.name} table`) ?? []);

  const NavBtn = ({ id, icon: Icon, label }: { id: Tab; icon: typeof Database; label: string }) => (
    <button onClick={() => { setTab(id); setMenu(false); }} className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${tab === id ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/50 dark:text-indigo-300" : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"}`}><Icon size={17} />{label}</button>
  );

  const sidebar = (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center gap-2.5 px-4 py-4">
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-indigo-600 text-white"><Database size={17} /></div>
        <div><div className="text-sm font-bold leading-tight">DBPilot AI</div><div className="text-[11px] text-slate-500">Chat with your database</div></div>
      </div>
      <nav className="space-y-1 px-3"><NavBtn id="chat" icon={MessageSquare} label="Chat" /><NavBtn id="schema" icon={Network} label="Schema explorer" /><NavBtn id="history" icon={History} label="History" /></nav>
      <div className="mt-5 flex items-center justify-between px-4 text-[11px] font-semibold uppercase tracking-wide text-slate-400">Databases<button onClick={() => setModal(true)} className="rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-800" aria-label="Add database"><Plus size={14} /></button></div>
      <div className="mt-1 flex-1 space-y-0.5 overflow-y-auto px-3">
        {conns.map((c) => (
          <div key={c.id} className={`group flex items-center rounded-lg ${c.id === active ? "bg-slate-100 dark:bg-slate-800" : "hover:bg-slate-50 dark:hover:bg-slate-800/50"}`}>
            <button className="flex min-w-0 flex-1 items-center gap-2 px-2.5 py-2 text-left" onClick={() => { setActive(c.id); setMenu(false); }}>
              <Plug size={14} className={c.id === active ? "text-emerald-500" : "text-slate-400"} />
              <span className="min-w-0"><span className="block truncate text-sm font-medium">{c.name}</span><span className="block truncate text-[11px] text-slate-500">{c.dialect} · {c.database}</span></span>
            </button>
            <button className="mr-1 rounded p-1.5 text-slate-400 opacity-0 hover:text-rose-500 group-hover:opacity-100" onClick={() => removeConn(c)} aria-label="Remove"><Trash2 size={14} /></button>
          </div>
        ))}
        <button className="btn-ghost mt-1 w-full justify-start border border-dashed border-slate-300 dark:border-slate-700" onClick={() => setModal(true)}><Plus size={15} />Connect database</button>
      </div>
      <div className="border-t border-slate-200 p-3 dark:border-slate-800">
        <button className="btn-ghost w-full justify-start" onClick={() => setDark(!dark)}>{dark ? <Sun size={16} /> : <Moon size={16} />}{dark ? "Light mode" : "Dark mode"}</button>
      </div>
    </aside>
  );

  return (
    <div className="flex h-screen overflow-hidden">
      <div className="hidden md:block">{sidebar}</div>
      {menu && <div className="fixed inset-0 z-40 flex md:hidden"><div className="h-full">{sidebar}</div><div className="flex-1 bg-black/40" onClick={() => setMenu(false)} /></div>}

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
          <button className="btn-ghost !p-1.5 md:hidden" onClick={() => setMenu(!menu)}>{menu ? <X size={18} /> : <Menu size={18} />}</button>
          <div className="min-w-0 flex-1"><h1 className="truncate text-sm font-semibold">{cur?.name ?? "No database selected"}</h1><p className="text-xs text-slate-500">{schema ? `${schema.tables.length} tables` : cur ? "Loading schema…" : "Connect a database to begin"}</p></div>
          {tab === "chat" && <button className="btn-ghost border border-slate-200 dark:border-slate-700" onClick={newChat}><SquarePen size={15} />New chat</button>}
        </header>

        {!llmOk && <div className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">GROQ_API_KEY is not set — add it to <code>backend/.env</code> and restart the backend to enable questions.</div>}
        {error && <div className="border-b border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-200">{error}</div>}

        <div className="flex-1 overflow-y-auto">
          {tab === "schema" && <SchemaExplorer schema={schema} loading={schemaLoading} onRefresh={() => active !== null && loadSchema(active, true)} onAsk={ask} />}
          {tab === "history" && <HistoryPanel items={history} onOpen={(h) => { openConversation(h.conversation_id).then(() => setTab("chat")); }} onDelete={(id) => { api.deleteHistory(id).then(() => { if (active !== null) loadHistory(active); }); }} onClear={() => { if (active !== null) api.clearHistory(active).then(() => loadHistory(active)); }} />}
          {tab === "chat" && (
            <div className="mx-auto max-w-4xl space-y-6 p-4 md:p-6">
              {msgs.length === 0 && (
                <div className="py-12 text-center">
                  <div className="mx-auto mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/30"><Database size={26} /></div>
                  <h2 className="text-xl font-bold">Ask anything about your data</h2>
                  <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">Questions become schema-aware, validated, read-only SQL. Follow-ups like “now only for 2026” work too.</p>
                  <div className="mx-auto mt-6 grid max-w-2xl gap-2 sm:grid-cols-2">{suggestions.map((s) => <button key={s} onClick={() => ask(s)} disabled={!llmOk} className="card px-4 py-3 text-left text-sm transition hover:border-indigo-400 disabled:opacity-50">{s}</button>)}</div>
                </div>
              )}
              {msgs.map((m, i) => (
                <div key={i} className="space-y-3">
                  <div className="flex justify-end"><div className="max-w-[85%] rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2.5 text-sm text-white">{m.q}</div></div>
                  {m.pending ? <div className="card flex items-center gap-2 p-4 text-sm text-slate-500"><Loader2 size={16} className="animate-spin" />Generating, validating and running SQL…</div> : m.r && <ResultCard r={m.r} dark={dark} />}
                </div>
              ))}
              <div ref={endRef} />
            </div>
          )}
        </div>

        {tab === "chat" && (
          <div className="border-t border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900 md:p-4">
            <form className="mx-auto flex max-w-4xl gap-2" onSubmit={(e) => { e.preventDefault(); ask(input); }}>
              <input className="input !py-2.5" value={input} onChange={(e) => setInput(e.target.value)} disabled={active === null} maxLength={1500} placeholder={active === null ? "Connect a database first" : "Ask a question about your data…"} />
              <button className="btn-primary !px-4" disabled={busy || !input.trim() || active === null}>{busy ? <Loader2 size={17} className="animate-spin" /> : <Send size={17} />}</button>
            </form>
          </div>
        )}
      </main>
      {modal && <ConnectionModal onClose={() => setModal(false)} onAdded={(c) => { setConns((p) => [...p, c]); setActive(c.id); }} />}
    </div>
  );
}
