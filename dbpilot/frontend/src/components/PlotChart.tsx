import { useEffect, useRef, useState } from "react";
import type { ChartSpec, ChartType, Result } from "../types";

const COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#06b6d4", "#a855f7", "#84cc16", "#f97316"];

export default function PlotChart({ result, spec, dark }: { result: Result; spec: ChartSpec; dark: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const [type, setType] = useState<ChartType>(spec.type);

  useEffect(() => {
    let alive = true;
    let plotly: any;
    const el = ref.current;
    (async () => {
      plotly = (await import("plotly.js-basic-dist-min")).default;
      if (!alive || !el) return;
      const xi = result.columns.indexOf(spec.x);
      const xs = result.rows.map((r) => r[xi]);
      const fg = dark ? "#cbd5e1" : "#334155";
      const grid = dark ? "#1e293b" : "#e2e8f0";
      let data: any[];
      if (type === "pie") {
        const yi = result.columns.indexOf(spec.y[0]);
        data = [{ type: "pie", labels: xs, values: result.rows.map((r) => r[yi]), hole: 0.45, marker: { colors: COLORS }, textinfo: "label+percent" }];
      } else {
        data = spec.y.map((y, i) => {
          const yi = result.columns.indexOf(y);
          const base: any = { x: xs, y: result.rows.map((r) => r[yi]), name: y, marker: { color: COLORS[i % COLORS.length] }, line: { color: COLORS[i % COLORS.length], width: 2.5 } };
          return type === "scatter" ? { ...base, type: "scatter", mode: "markers" } : type === "line" ? { ...base, type: "scatter", mode: "lines+markers" } : { ...base, type: "bar" };
        });
      }
      plotly.react(el, data, {
        paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { color: fg, family: "Inter, sans-serif", size: 12 },
        margin: { t: 20, r: 20, b: 60, l: 60 }, showlegend: spec.y.length > 1 || type === "pie", legend: { orientation: "h", y: -0.25 },
        xaxis: { title: { text: spec.x }, gridcolor: grid, automargin: true }, yaxis: { title: { text: spec.y.length === 1 ? spec.y[0] : "" }, gridcolor: grid, automargin: true },
      }, { responsive: true, displaylogo: false });
    })();
    return () => { alive = false; if (plotly && el) plotly.purge(el); };
  }, [result, spec, type, dark]);

  return (
    <div>
      <div className="mb-2 flex gap-1">
        {(["bar", "line", "pie", "scatter"] as ChartType[]).map((t) => (
          <button key={t} onClick={() => setType(t)} className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize ${type === t ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"}`}>{t}</button>
        ))}
      </div>
      <div ref={ref} className="h-80 w-full" />
    </div>
  );
}
