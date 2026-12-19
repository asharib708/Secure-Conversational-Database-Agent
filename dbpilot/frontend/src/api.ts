import type { ChatResponse, Conn, HistoryItem, Schema } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${path}`, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) {
    let msg = r.statusText;
    try { const j = await r.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch { /* ignore */ }
    throw new Error(msg);
  }
  return r.json();
}
const post = (b: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(b) });

export const api = {
  health: () => req<{ status: string; llm_configured: boolean; model: string }>("/health"),
  connections: () => req<Conn[]>("/connections"),
  testConnection: (b: unknown) => req<{ ok: boolean }>("/connections/test", post(b)),
  addConnection: (b: unknown) => req<Conn>("/connections", post(b)),
  deleteConnection: (id: number) => req<{ ok: boolean }>(`/connections/${id}`, { method: "DELETE" }),
  schema: (id: number, refresh = false) => req<Schema>(`/connections/${id}/schema${refresh ? "?refresh=true" : ""}`),
  chat: (b: { connection_id: number; question: string; conversation_id?: string }) => req<ChatResponse>("/chat", post(b)),
  conversation: (id: string) => req<ChatResponse[]>(`/conversations/${id}`),
  history: (connectionId: number) => req<HistoryItem[]>(`/history?connection_id=${connectionId}`),
  deleteHistory: (id: number) => req<{ ok: boolean }>(`/history/${id}`, { method: "DELETE" }),
  clearHistory: (cid: number) => req<{ ok: boolean }>(`/connections/${cid}/history`, { method: "DELETE" }),
  csvUrl: (historyId: number) => `/api/history/${historyId}/export.csv`,
};
