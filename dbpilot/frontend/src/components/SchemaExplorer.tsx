import { ArrowRight, Key, Link2, RefreshCw, Search, Table2 } from "lucide-react";
import { useState } from "react";
import type { Schema } from "../types";

export default function SchemaExplorer({ schema, loading, onRefresh, onAsk }: { schema: Schema | null; loading: boolean; onRefresh: () => void; onAsk: (q: string) => void }) {
  const [q, setQ] = useState("");
  if (!schema) return <div className="p-8 text-sm text-slate-500">{loading ? "Discovering schema…" : "No schema loaded."}</div>;
  const rels = schema.tables.flatMap((t) => t.foreign_keys.map((f) => `${t.name}.${f.columns.join(",")} → ${f.ref_table}.${f.ref_columns.join(",")}`));
  const tables = schema.tables.filter((t) => t.name.toLowerCase().includes(q.toLowerCase()) || t.columns.some((c) => c.name.toLowerCase().includes(q.toLowerCase())));
  return (
    <div className="mx-auto max-w-6xl space-y-5 p-4 md:p-6">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1"><Search size={15} className="absolute left-3 top-3 text-slate-400" /><input className="input pl-9" placeholder="Search tables and columns…" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <button className="btn-ghost border border-slate-200 dark:border-slate-800" onClick={onRefresh} disabled={loading}><RefreshCw size={15} className={loading ? "animate-spin" : ""} />Rescan</button>
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {tables.map((t) => (
          <div key={t.name} className="card overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-4 py-2.5 dark:border-slate-800 dark:bg-slate-900/60">
              <span className="flex items-center gap-2 font-semibold"><Table2 size={15} className="text-indigo-500" />{t.name}</span>
              <span className="text-xs text-slate-500">{t.row_count?.toLocaleString() ?? "?"} rows</span>
            </div>
            <ul className="divide-y divide-slate-100 text-sm dark:divide-slate-800">
              {t.columns.map((c) => {
                const fk = t.foreign_keys.find((f) => f.columns.includes(c.name));
                return (
                  <li key={c.name} className="flex items-center gap-2 px-4 py-1.5">
                    {c.primary_key ? <Key size={13} className="text-amber-500" /> : fk ? <Link2 size={13} className="text-sky-500" /> : <span className="w-[13px]" />}
                    <span className="font-mono text-[13px]">{c.name}</span>
                    {fk && <span className="flex items-center gap-0.5 text-[11px] text-sky-600 dark:text-sky-400"><ArrowRight size={10} />{fk.ref_table}</span>}
                    <span className="ml-auto text-xs text-slate-400">{c.type.toLowerCase()}</span>
                  </li>
                );
              })}
            </ul>
            <button className="w-full border-t border-slate-100 px-4 py-2 text-left text-xs text-indigo-600 hover:bg-indigo-50 dark:border-slate-800 dark:text-indigo-400 dark:hover:bg-indigo-950/30" onClick={() => onAsk(`Show me a summary of the ${t.name} table`)}>Ask about {t.name} →</button>
          </div>
        ))}
      </div>
      {rels.length > 0 && (
        <div className="card p-4">
          <h3 className="mb-2 text-sm font-semibold">Relationships ({rels.length})</h3>
          <div className="grid gap-1 font-mono text-xs text-slate-600 dark:text-slate-400 md:grid-cols-2">{rels.map((r) => <div key={r}>{r}</div>)}</div>
        </div>
      )}
    </div>
  );
}
