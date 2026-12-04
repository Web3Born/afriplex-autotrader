import { useEffect, useMemo, useState } from "react";
import { getDataset } from "./api";

const START = 10000;
const usd = (n: number) =>
  "$" + n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function Replay() {
  const [rets, setRets] = useState<number[] | null>(null);
  const [err, setErr] = useState(false);
  const [cost, setCost] = useState("10");
  const [alloc, setAlloc] = useState("10");
  const [running, setRunning] = useState(false);
  const [i, setI] = useState(0);

  useEffect(() => {
    getDataset("backtest_trades", 5000)
      .then((d) => {
        const hold = d.rows
          .filter((r) => r.split === "HOLDOUT")
          .sort((a, b) => a.signal_time.localeCompare(b.signal_time))
          .map((r) => parseFloat(r.gross_return_pct))
          .filter((x) => !isNaN(x));
        setRets(hold);
      })
      .catch(() => setErr(true));
  }, []);

  const sim = useMemo(() => {
    const eq = [START];
    const nets: number[] = [];
    if (!rets) return { eq, nets };
    const c = (Number(cost) || 0) / 100;
    const a = Math.min(Math.max(Number(alloc) || 0, 1), 100) / 100;
    for (const g of rets) {
      nets.push(g - c);
      eq.push(eq[eq.length - 1] * (1 + (a * (g - c)) / 100));
    }
    return { eq, nets };
  }, [rets, cost, alloc]);

  const n = rets ? rets.length : 0;
  const done = n > 0 && i >= n;

  useEffect(() => {
    if (!running || n === 0) return;
    const id = window.setInterval(() => setI((p) => Math.min(p + 1, n)), 90);
    return () => window.clearInterval(id);
  }, [running, n]);
  useEffect(() => { if (done) setRunning(false); }, [done]);

  const shown = sim.eq.slice(0, i + 1);
  const equity = shown[shown.length - 1];
  const pct = (equity / START - 1) * 100;
  const wins = sim.nets.slice(0, i).filter((x) => x > 0).length;
  const lo = Math.min(...sim.eq), hi = Math.max(...sim.eq);
  const W = 600, H = 150;
  const pts = shown.map((v, k) =>
    ((k / Math.max(n, 1)) * W).toFixed(1) + "," + (H - 8 - ((v - lo) / (hi - lo || 1)) * (H - 16)).toFixed(1)
  ).join(" ");
  const baseY = H - 8 - ((START - lo) / (hi - lo || 1)) * (H - 16);

  const start = () => { if (done) setI(0); setRunning(true); };
  const reset = () => { setRunning(false); setI(0); };

  if (err) return <section className="card"><div className="h">Paper bot replay</div><div className="p">API offline.</div></section>;
  return (
    <section className="card">
      <div className="h">Paper bot: replay of holdout signals</div>
      <div className="p">
        Steps through the {n} HOLDOUT trades from your backtest in order, applying your cost
        assumption. This is a replay of past data, not a live bot: no live price or signal feed is connected.
      </div>
      <div className="row2">
        <label className="fld"><span>Round-trip cost (bps)</span>
          <input className="inp" inputMode="decimal" value={cost} disabled={running}
            onChange={(e) => setCost(e.target.value)} />
        </label>
        <label className="fld"><span>Size per trade (% of balance)</span>
          <input className="inp" inputMode="decimal" value={alloc} disabled={running}
            onChange={(e) => setAlloc(e.target.value)} />
        </label>
      </div>
      <svg viewBox={"0 0 " + W + " " + H} className="chart" style={{ marginTop: 12 }} role="img"
        aria-label="Replay equity curve">
        <line x1="0" x2={W} y1={baseY} y2={baseY} className="gl" strokeDasharray="4 4" />
        <polyline points={pts} fill="none" stroke={pct >= 0 ? "#10b981" : "#ef4444"} strokeWidth="2.5" strokeLinejoin="round" />
      </svg>
      <div className="kpis" style={{ marginTop: 12 }}>
        <div className="card"><div className="lbl">Balance</div><div className={"val " + (pct >= 0 ? "up" : "dn")}>{usd(equity)}</div></div>
        <div className="card"><div className="lbl">Return</div><div className={"val " + (pct >= 0 ? "up" : "dn")}>{pct.toFixed(2)}%</div></div>
        <div className="card"><div className="lbl">Trades</div><div className="val">{i} / {n}</div></div>
        <div className="card"><div className="lbl">Win rate</div><div className="val">{i ? Math.round((wins / i) * 100) : 0}%</div></div>
      </div>
      <div className="row2">
        {running
          ? <button className="btn sell" onClick={() => setRunning(false)}>Stop</button>
          : <button className="btn" disabled={!rets || n === 0} onClick={start}>{done ? "Run again" : i > 0 ? "Resume bot" : "Start paper bot"}</button>}
        <button className="btn ghost" onClick={reset}>Reset</button>
      </div>
      {done && (
        <div className="alert">
          Replay finished: {n} holdout trades at {cost} bps ended at {usd(equity)} ({pct.toFixed(2)}%).
          Past results do not predict future ones.
        </div>
      )}
    </section>
  );
}
