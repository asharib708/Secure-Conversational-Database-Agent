import { Check, Copy } from "lucide-react";
import { useState } from "react";

const KW = /\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|HAVING|LIMIT|JOIN|LEFT|RIGHT|INNER|OUTER|FULL|ON|AS|AND|OR|NOT|IN|IS|NULL|LIKE|BETWEEN|CASE|WHEN|THEN|ELSE|END|WITH|UNION|ALL|DISTINCT|DESC|ASC|OVER|PARTITION BY|COUNT|SUM|AVG|MIN|MAX|ROUND|CAST|COALESCE|STRFTIME|DATE|EXTRACT)\b/gi;

function highlight(sql: string) {
  const parts = sql.split(/('(?:[^']|'')*'|\b\d+(?:\.\d+)?\b)/g);
  return parts.map((p, i) => {
    if (i % 2 === 1) return <span key={i} className={p.startsWith("'") ? "text-emerald-500" : "text-amber-500"}>{p}</span>;
    return p.split(KW).map((q, j) => (j % 2 === 1 ? <span key={`${i}-${j}`} className="font-semibold text-indigo-500 dark:text-indigo-400">{q.toUpperCase()}</span> : q));
  });
}

export default function SqlView({ sql }: { sql: string }) {
  const [copied, setCopied] = useState(false);
  const pretty = sql.replace(/\s+(FROM|WHERE|GROUP BY|ORDER BY|HAVING|LIMIT|LEFT JOIN|INNER JOIN|JOIN|UNION)\b/gi, "\n$1").replace(/,\s*(?=\w+\()/g, ", ");
  return (
    <div className="relative rounded-lg bg-slate-100 dark:bg-slate-950">
      <button className="btn-ghost absolute right-2 top-2 !px-2 !py-1 text-xs" onClick={() => { navigator.clipboard.writeText(sql); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>
        {copied ? <Check size={14} /> : <Copy size={14} />}{copied ? "Copied" : "Copy"}
      </button>
      <pre className="overflow-x-auto p-4 pr-24 font-mono text-[13px] leading-relaxed"><code>{highlight(pretty)}</code></pre>
    </div>
  );
}
