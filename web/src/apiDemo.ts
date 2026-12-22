import type { DatasetMeta, DatasetResponse, OrderInput, PaperState } from "./apiLive";
import { localOrder, localReset, localState } from "./paperLocal";

type Stored = DatasetMeta & { file_mtime_ms: number };
const cache = new Map<string, Promise<unknown>>();

function loadJson<T>(file: string): Promise<T> {
  let p = cache.get(file);
  if (!p) {
    p = fetch("/demo/" + file).then((r) => {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
    cache.set(file, p);
  }
  return p as Promise<T>;
}

export const getHealth = () =>
  Promise.resolve({ status: "ok", mode: "static_demo", live_trading: false });

export const getDatasets = async (): Promise<DatasetMeta[]> => {
  const list = await loadJson<Stored[]>("datasets.json");
  return list.map((d) => ({
    ...d,
    file_age_seconds: Math.max(0, Math.round((Date.now() - d.file_mtime_ms) / 1000)),
  }));
};

export const getDataset = async (name: string, limit = 500): Promise<DatasetResponse> => {
  const d = await loadJson<DatasetResponse>(name + ".json");
  const rows = d.rows.slice(-limit);
  return { ...d, returned: rows.length, rows };
};

async function lastCandle() {
  const c = await getDataset("candles", 1);
  const r = c.rows[c.rows.length - 1];
  return { price: parseFloat(r.close), time: Number(r.open_time) };
}

export const getPaperState = async (): Promise<PaperState> => {
  const c = await lastCandle();
  return localState(c.price, c.time);
};
export const placeOrder = async (o: OrderInput) => {
  const c = await lastCandle();
  return localOrder(o, c.price);
};
export const resetPaper = async () => {
  localReset();
  return { ok: true };
};
