import { Sparkles } from "lucide-react";

const inline = (s: string) => s.split(/(\*\*[^*]+\*\*)/g).map((p, i) => (p.startsWith("**") ? <strong key={i}>{p.slice(2, -2)}</strong> : p));

export default function Insights({ text }: { text: string }) {
  if (!text.trim()) return null;
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  return (
    <div className="rounded-lg border border-indigo-200 bg-indigo-50/60 p-4 dark:border-indigo-900 dark:bg-indigo-950/30">
      <div className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-indigo-700 dark:text-indigo-300"><Sparkles size={15} />AI insights</div>
      <ul className="space-y-1.5 text-sm">
        {lines.map((l, i) => <li key={i} className="flex gap-2"><span className="text-indigo-400">•</span><span>{inline(l.replace(/^[-*•]\s*/, ""))}</span></li>)}
      </ul>
    </div>
  );
}
