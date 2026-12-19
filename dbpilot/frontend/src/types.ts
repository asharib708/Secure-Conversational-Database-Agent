export interface Conn { id: number; name: string; dialect: string; host?: string | null; database?: string | null }
export interface Column { name: string; type: string; nullable: boolean; primary_key: boolean; values?: string[] }
export interface ForeignKey { columns: string[]; ref_table: string; ref_columns: string[] }
export interface Table { name: string; columns: Column[]; foreign_keys: ForeignKey[]; row_count: number | null }
export interface Schema { tables: Table[] }
export interface Result { columns: string[]; rows: (string | number | boolean | null)[][]; row_count: number; truncated: boolean; elapsed_ms: number }
export interface TraceStep { step: string; status: string; detail: string; ms: number }
export type ChartType = "bar" | "line" | "pie" | "scatter";
export interface ChartSpec { type: ChartType; x: string; y: string[] }
export interface ChatResponse {
  id: number | null; conversation_id: string; question: string; status: "success" | "failed" | "declined" | "error" | "blocked";
  message: string; sql: string | null; result: Result | null; insights: string; chart: ChartSpec | null; trace: TraceStep[]; attempts?: number;
}
export interface HistoryItem { id: number; connection_id: number; conversation_id: string; question: string; sql: string | null; ok: boolean; row_count: number; created_at: string }
