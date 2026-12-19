import { AlertCircle, BarChart3, Code2, Download, ListChecks, Table2 } from "lucide-react";
import { useState } from "react";
import { api } from "../api";
import type { ChatResponse } from "../types";
import DataTable from "./DataTable";
import Insights from "./Insights";
import PlotChart from "./PlotChart";
import SqlView from "./SqlView";
import Trace from "./Trace";

const TABS = [["table", "Results", Table2], ["chart", "Chart", BarChart3], ["sql", "SQL", Code2], ["trace", "Trace", ListChecks]] as const;

export default function ResultCard({ r, dark }: { r: ChatResponse; dark: boolean }) {
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("table");
  const [showTrace, setShowTrace] = useState(false);
  const ok = r.status === "success" && r.result;

  if (!ok) {
    const tone = r.status === "declined" || r.status === "blocked" ? "amber" : "rose";
    return (
      <div className="card space-y-3 p-4">
        <div className={`flex gap-2 rounded-lg p-3 text-sm ${tone === "amber" ? "bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-200" : "bg-rose-50 text-rose-800 dark:bg-rose-950/40 dark:text-rose-200"}`}>
          <AlertCircle size={18} className="mt-0.5 shrink-0" /><span>{r.message || "Something went wrong."}</span>
        </div>
        {r.sql && r.status === "failed" && <SqlView sql={r.sql} />}
        {r.trace.length > 0 && <button className="text-xs text-slate-500 underline" onClick={() => setShowTrace(!showTrace)}>{showTrace ? "Hide" : "Show"} execution trace</button>}
        {showTrace && <Trace steps={r.trace} />}
      </div>
    );
  }
  return (
    <div className="card space-y-4 p-4">
      <Insights text={r.insights} />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-1 rounded-lg bg-slate-100 p-1 dark:bg-slate-800">
          {TABS.filter(([k]) => k !== "chart" || r.chart).map(([k, label, Icon]) => (
            <button key={k} onClick={() => setTab(k)} className={`flex items-center gap-1.5 rounded-md px-3 py-1 text-sm font-medium ${tab === k ? "bg-white shadow-sm dark:bg-slate-700" : "text-slate-500"}`}><Icon size={14} />{label}</button>
          ))}
        </div>
        {r.id && <a className="btn-ghost text-sm" href={api.csvUrl(r.id)} download><Download size={15} />Export CSV</a>}
      </div>
      {tab === "table" && <DataTable result={r.result!} />}
      {tab === "chart" && r.chart && <PlotChart result={r.result!} spec={r.chart} dark={dark} />}
      {tab === "sql" && <SqlView sql={r.sql!} />}
      {tab === "trace" && <Trace steps={r.trace} />}
    </div>
  );
}
