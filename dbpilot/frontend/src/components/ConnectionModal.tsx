import { Loader2, X } from "lucide-react";
import { useState } from "react";
import { api } from "../api";
import type { Conn } from "../types";

const DEFAULTS: Record<string, string> = { sqlite: "", mysql: "3306", postgresql: "5432" };

export default function ConnectionModal({ onClose, onAdded }: { onClose: () => void; onAdded: (c: Conn) => void }) {
  const [f, setF] = useState({ name: "", dialect: "postgresql", host: "localhost", port: "5432", username: "", password: "", database: "" });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const set = (k: string, v: string) => setF((p) => ({ ...p, [k]: v, ...(k === "dialect" ? { port: DEFAULTS[v] } : {}) }));
  const body = () => ({ name: f.name || f.database, dialect: f.dialect, params: f.dialect === "sqlite" ? { database: f.database } : { host: f.host, port: f.port, username: f.username, password: f.password, database: f.database } });
  const run = async (save: boolean) => {
    setBusy(true); setMsg(null);
    try {
      if (save) { onAdded(await api.addConnection(body())); onClose(); }
      else { await api.testConnection(body()); setMsg({ ok: true, text: "Connection successful." }); }
    } catch (e) { setMsg({ ok: false, text: (e as Error).message }); }
    setBusy(false);
  };
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={onClose}>
      <div className="card w-full max-w-lg p-6" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between"><h2 className="text-lg font-semibold">Connect a database</h2><button className="btn-ghost !p-1" onClick={onClose}><X size={18} /></button></div>
        <div className="grid grid-cols-2 gap-3">
          <label className="col-span-2 text-sm">Connection name<input className="input mt-1" value={f.name} onChange={(e) => set("name", e.target.value)} placeholder="Production analytics" /></label>
          <label className="col-span-2 text-sm">Engine
            <select className="input mt-1" value={f.dialect} onChange={(e) => set("dialect", e.target.value)}><option value="postgresql">PostgreSQL</option><option value="mysql">MySQL</option><option value="sqlite">SQLite</option></select>
          </label>
          {f.dialect === "sqlite" ? (
            <label className="col-span-2 text-sm">SQLite file (inside the server data directory)<input className="input mt-1" value={f.database} onChange={(e) => set("database", e.target.value)} placeholder="mydata.db" /></label>
          ) : (<>
            <label className="text-sm">Host<input className="input mt-1" value={f.host} onChange={(e) => set("host", e.target.value)} /></label>
            <label className="text-sm">Port<input className="input mt-1" value={f.port} onChange={(e) => set("port", e.target.value)} /></label>
            <label className="text-sm">Username<input className="input mt-1" value={f.username} onChange={(e) => set("username", e.target.value)} autoComplete="off" /></label>
            <label className="text-sm">Password<input type="password" className="input mt-1" value={f.password} onChange={(e) => set("password", e.target.value)} autoComplete="new-password" /></label>
            <label className="col-span-2 text-sm">Database<input className="input mt-1" value={f.database} onChange={(e) => set("database", e.target.value)} /></label>
          </>)}
        </div>
        <p className="mt-3 text-xs text-slate-500">Credentials are encrypted at rest. Use a read-only database user for defense in depth — DBPilot also enforces read-only sessions and validates every query.</p>
        {msg && <p className={`mt-3 rounded-lg p-2 text-sm ${msg.ok ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300" : "bg-rose-50 text-rose-700 dark:bg-rose-950/40 dark:text-rose-300"}`}>{msg.text}</p>}
        <div className="mt-5 flex justify-end gap-2">
          <button className="btn-ghost border border-slate-200 dark:border-slate-700" disabled={busy || !f.database} onClick={() => run(false)}>Test</button>
          <button className="btn-primary" disabled={busy || !f.database} onClick={() => run(true)}>{busy && <Loader2 size={15} className="animate-spin" />}Connect</button>
        </div>
      </div>
    </div>
  );
}
