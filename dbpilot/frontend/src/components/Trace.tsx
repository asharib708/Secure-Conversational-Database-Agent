import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import type { TraceStep } from "../types";

export default function Trace({ steps }: { steps: TraceStep[] }) {
  return (
    <ol className="space-y-2">
      {steps.map((s, i) => {
        const ok = s.status === "ok";
        const Icon = ok ? CheckCircle2 : s.status === "declined" ? AlertTriangle : XCircle;
        return (
          <li key={i} className="flex gap-3 rounded-lg border border-slate-200 p-3 dark:border-slate-800">
            <Icon size={18} className={`mt-0.5 shrink-0 ${ok ? "text-emerald-500" : s.status === "declined" ? "text-amber-500" : "text-rose-500"}`} />
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-sm font-medium">{s.step}</span>
                <span className="text-xs text-slate-500">{s.ms} ms</span>
              </div>
              <p className="break-words text-xs text-slate-500 dark:text-slate-400">{s.detail}</p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
