const BASE = "http://127.0.0.1:8000";

export type DatasetMeta = {
  name: string; file: string; available: boolean;
  rows?: number; file_age_seconds?: number;
};
export type Row = Record<string, string>;
export type DatasetResponse = {
  meta: DatasetMeta; total_rows: number; returned: number; rows: Row[];
};

async function get<T>(path: string): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const r = await fetch(BASE + path, { signal: ctrl.signal });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return (await r.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export const getHealth = () =>
  get<{ status: string; mode: string; live_trading: boolean }>("/health");
export const getDatasets = () => get<DatasetMeta[]>("/datasets");
export const getDataset = (name: string, limit = 500) =>
  get<DatasetResponse>("/datasets/" + name + "?limit=" + limit);

export type PaperTrade = {
  id: number; time_utc: string; side: "BUY" | "SELL";
  fill_price: number; qty: number; notional: number; fee: number;
};
export type PaperState = {
  start_cash: number; cash: number; qty: number; avg_entry: number;
  mark_price: number; mark_time_ms: number; equity: number;
  unrealized: number; realized: number; fees: number;
  trades: PaperTrade[]; price_source: string;
};
export type OrderInput = {
  side: "BUY" | "SELL"; size_usd: number; fee_bps: number;
  slip_bps: number; all?: boolean;
};

async function post<T>(path: string, body: unknown): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 5000);
  try {
    const r = await fetch(BASE + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error((j as { error?: string }).error || "HTTP " + r.status);
    return j as T;
  } finally {
    clearTimeout(timer);
  }
}

export const getPaperState = () => get<PaperState>("/paper/state");
export const placeOrder = (o: OrderInput) =>
  post<{ ok: boolean; fill_price: number; qty: number; notional: number; fee: number }>("/paper/order", o);
export const resetPaper = () => post<{ ok: boolean }>("/paper/reset", {});
