import type { Result } from "../types";

export default function DataTable({ result }: { result: Result }) {
  if (!result.row_count) return <p className="p-4 text-sm text-slate-500">Query returned no rows.</p>;
  const isNum = (i: number) => result.rows.every((r) => r[i] === null || typeof r[i] === "number");
  const fmt = (v: unknown) => (v === null ? <span className="text-slate-400">NULL</span> : typeof v === "number" ? (Number.isInteger(v) ? v : v.toLocaleString(undefined, { maximumFractionDigits: 2 })) : String(v));
  return (
    <div>
      <div className="max-h-96 overflow-auto rounded-lg border border-slate-200 dark:border-slate-800">
        <table className="w-full text-left text-sm">
          <thead className="sticky top-0 bg-slate-100 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-800 dark:text-slate-400">
            <tr>{result.columns.map((c, i) => <th key={c + i} className={`whitespace-nowrap px-3 py-2 font-semibold ${isNum(i) ? "text-right" : ""}`}>{c}</th>)}</tr>
          </thead>
          <tbody>
            {result.rows.map((r, ri) => (
              <tr key={ri} className="border-t border-slate-100 odd:bg-white even:bg-slate-50/60 dark:border-slate-800 dark:odd:bg-slate-900 dark:even:bg-slate-900/50">
                {r.map((v, ci) => <td key={ci} className={`whitespace-nowrap px-3 py-1.5 ${isNum(ci) ? "text-right tabular-nums" : ""}`}>{fmt(v)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-slate-500">{result.row_count} row{result.row_count !== 1 && "s"} · {result.elapsed_ms} ms{result.truncated && " · truncated at the row limit"}</p>
    </div>
  );
}
