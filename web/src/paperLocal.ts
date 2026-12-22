import type { OrderInput, PaperState } from "./apiLive";

const KEY = "afriplex_paper_ledger_v1";
const START_CASH = 10000;

type Fill = {
  id: number; time_utc: string; side: "BUY" | "SELL";
  fill_price: number; qty: number; notional: number; fee: number;
};

function read(): Fill[] {
  try {
    const raw = localStorage.getItem(KEY);
    const v = raw ? JSON.parse(raw) : [];
    if (!Array.isArray(v)) return [];
    return (v as Fill[]).filter(
      (r) => (r.side === "BUY" || r.side === "SELL") &&
        Number.isFinite(r.qty) && Number.isFinite(r.fill_price) && Number.isFinite(r.fee)
    );
  } catch {
    return [];
  }
}

function write(rows: Fill[]): boolean {
  try {
    localStorage.setItem(KEY, JSON.stringify(rows));
    return true;
  } catch {
    return false;
  }
}

function compute(rows: Fill[]) {
  let cash = START_CASH, qty = 0, basis = 0, realized = 0, fees = 0;
  for (const r of rows) {
    fees += r.fee;
    if (r.side === "BUY") {
      cash -= r.qty * r.fill_price + r.fee;
      basis += r.qty * r.fill_price + r.fee;
      qty += r.qty;
    } else {
      const avg = qty > 1e-12 ? basis / qty : 0;
      realized += r.qty * r.fill_price - r.fee - r.qty * avg;
      cash += r.qty * r.fill_price - r.fee;
      basis -= r.qty * avg;
      qty -= r.qty;
      if (qty < 1e-9) { qty = 0; basis = 0; }
    }
  }
  return { cash, qty, avg: qty > 1e-12 ? basis / qty : 0, realized, fees };
}

export function localState(price: number, ptime: number): PaperState {
  const rows = read();
  const c = compute(rows);
  return {
    start_cash: START_CASH, cash: c.cash, qty: c.qty, avg_entry: c.avg,
    mark_price: price, mark_time_ms: ptime,
    equity: c.cash + c.qty * price,
    unrealized: c.qty ? c.qty * (price - c.avg) : 0,
    realized: c.realized, fees: c.fees,
    trades: rows.slice(-50).reverse(),
    price_source: "historical snapshot, not live. Saved in this browser only",
  };
}

export function localOrder(o: OrderInput, price: number) {
  if (o.side !== "BUY" && o.side !== "SELL") throw new Error("side must be BUY or SELL");
  const size = Number(o.size_usd), feeBps = Number(o.fee_bps), slipBps = Number(o.slip_bps);
  if (![size, feeBps, slipBps].every(Number.isFinite)) throw new Error("Numbers required");
  if (feeBps < 0 || feeBps > 100 || slipBps < 0 || slipBps > 200)
    throw new Error("Fee must be 0-100 bps and slippage 0-200 bps");
  const sellAll = !!o.all && o.side === "SELL";
  if (!sellAll && !(size >= 1 && size <= 1_000_000))
    throw new Error("Size must be between $1 and $1,000,000");

  const rows = read();
  const c = compute(rows);
  const fill = o.side === "BUY" ? price * (1 + slipBps / 10000) : price * (1 - slipBps / 10000);
  let qty: number, notional: number, fee: number;
  if (o.side === "BUY") {
    notional = size;
    qty = notional / fill;
    fee = (notional * feeBps) / 10000;
    if (c.cash < notional + fee) throw new Error("Not enough simulated cash");
  } else {
    qty = sellAll ? c.qty : size / fill;
    if (c.qty <= 1e-9 || qty > c.qty + 1e-9) throw new Error("Not enough simulated SOL to sell");
    qty = Math.min(qty, c.qty);
    notional = qty * fill;
    fee = (notional * feeBps) / 10000;
  }
  rows.push({
    id: rows.length + 1, time_utc: new Date().toISOString().slice(0, 19) + "Z",
    side: o.side, fill_price: fill, qty, notional, fee,
  });
  if (!write(rows)) throw new Error("Browser storage is unavailable, so the order was not saved");
  return { ok: true, fill_price: fill, qty, notional, fee };
}

export function localReset() {
  try { localStorage.removeItem(KEY); } catch { /* nothing to clear */ }
}
