import { CheckCircle2, Trash2, XCircle } from "lucide-react";
import type { HistoryItem } from "../types";

export default function HistoryPanel({ items, onOpen, onDelete, onClear }: { items: HistoryItem[]; onOpen: (h: HistoryItem) => void; onDelete: (id: number) => void; onClear: () => void }) {
  return (
    <div className="mx-auto max-w-4xl space-y-3 p-4 md:p-6">
      <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Query history</h2>{items.length > 0 && <button className="btn-ghost text-rose-600" onClick={onClear}><Trash2 size={15} />Clear all</button>}</div>
      {items.length === 0 && <p className="text-sm text-slate-500">No queries yet for this database.</p>}
      {items.map((h) => (
        <div key={h.id} className="card group flex items-start gap-3 p-3">
          {h.ok ? <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-emerald-500" /> : <XCircle size={18} className="mt-0.5 shrink-0 text-rose-500" />}
          <button className="min-w-0 flex-1 text-left" onClick={() => onOpen(h)}>
            <div className="truncate text-sm font-medium">{h.question}</div>
            {h.sql && <div className="mt-0.5 truncate font-mono text-xs text-slate-500">{h.sql}</div>}
            <div className="mt-1 text-xs text-slate-400">{new Date(h.created_at).toLocaleString()} · {h.row_count} rows</div>
          </button>
          <button className="btn-ghost !p-1.5 opacity-0 group-hover:opacity-100" onClick={() => onDelete(h.id)} aria-label="Delete"><Trash2 size={15} /></button>
        </div>
      ))}
    </div>
  );
}
