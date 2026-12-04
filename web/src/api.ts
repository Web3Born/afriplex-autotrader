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
