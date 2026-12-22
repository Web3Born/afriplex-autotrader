import { useEffect, useState } from "react";
import { getDataset, getDatasets, getHealth } from "./api";
import type { DatasetMeta, Row } from "./api";

function CountUp({ to }: { to: number }) {
  const [v, setV] = useState(0);
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || to === 0) { setV(to); return; }
    let raf = 0;
    const t0 = performance.now();
    const step = (t: number) => {
      const p = Math.min((t - t0) / 900, 1);
      setV(Math.round(to * (1 - Math.pow(1 - p, 3))));
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [to]);
  return <>{v.toLocaleString()}</>;
}

function age(s?: number) {
  if (s === undefined) return "unknown";
  if (s < 3600) return Math.round(s / 60) + " min old";
  if (s < 86400) return Math.round(s / 3600) + " h old";
  return (s / 86400).toFixed(1) + " days old";
}

function Chart({ values }: { values: number[] }) {
  if (values.length < 2) return <div className="p">No candle data.</div>;
  const W = 600, H = 260;
  const min = Math.min(...values), max = Math.max(...values);
  const d = values.map((v, i) => {
    const x = (i / (values.length - 1)) * W;
    const y = H - 14 - ((v - min) / (max - min || 1)) * (H - 28);
    return (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
  }).join(" ");
  return (
    <svg viewBox={"0 0 " + W + " " + H} className="chart" role="img"
      aria-label="SOL-USD price over the last 24 hours of the snapshot">
      <defs>
        <linearGradient id="fillg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#10b981" stopOpacity="0.28" />
          <stop offset="1" stopColor="#10b981" stopOpacity="0" />
        </linearGradient>
      </defs>
      {[0.25, 0.5, 0.75].map((f) => (
        <line key={f} x1="0" x2={W} y1={H * f} y2={H * f} className="gl" />
      ))}
      <path d={d + " L" + W + " " + H + " L0 " + H + " Z"} fill="url(#fillg)" className="area" />
      <path d={d} pathLength={1} fill="none" className="line" />
    </svg>
  );
}

export default function Overview() {
  const [online, setOnline] = useState<boolean | null>(null);
  const [sets, setSets] = useState<DatasetMeta[]>([]);
  const [candles, setCandles] = useState<Row[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const h = await getHealth();
        setOnline(h.status === "ok" && h.live_trading === false);
        setSets(await getDatasets());
        setCandles((await getDataset("candles", 288)).rows);
      } catch {
        setOnline(false);
      }
    })();
  }, []);

  const closes = candles.map((r) => parseFloat(r.close)).filter((n) => !isNaN(n));
  const first = candles[0], last = candles[candles.length - 1];
  const fmt = (r?: Row) => (r ? new Date(Number(r.open_time)).toISOString().slice(0, 16).replace("T", " ") + " UTC" : "-");
  const rows = (n: string) => sets.find((d) => d.name === n)?.rows ?? 0;
  const candleAge = sets.find((d) => d.name === "candles")?.file_age_seconds;
  const stale = (candleAge ?? 0) > 3600;
  const lastClose = closes.length ? closes[closes.length - 1] : 0;
  const change = closes.length > 1 ? ((lastClose - closes[0]) / closes[0]) * 100 : 0;

  return (
    <div>
      {online === false && (
        <div className="alert err">
          Cannot reach the API at 127.0.0.1:8000. Start it with <code>python web/api/server.py</code>. No data is shown.
        </div>
      )}

      <section className="card">
        <div className="hero-top">
          <div>
            <div className="lbl">SOL-USD, last close in snapshot</div>
            <div className="price">{closes.length ? "$" + lastClose.toFixed(2) : "No data"}</div>
          </div>
          {closes.length > 1 && (
            <div className={"chg " + (change >= 0 ? "up" : "dn")}>
              {change >= 0 ? "+" : ""}{change.toFixed(2)}% over window
            </div>
          )}
        </div>
        <Chart values={closes} />
        <div className="hero-foot"><span>{fmt(first)}</span><span>{fmt(last)}</span></div>
        {candleAge !== undefined && <div className="alert">Historical snapshot, not live. {stale ? "Data is stale." : "Data is recent."}</div>}
        {closes.length > 0 && <div className="alert">Data quality: volume is 0 in this dataset, so no volume chart is shown.</div>}
      </section>

      <div className="kpis">
        <div className="card"><div className="lbl">Candles</div><div className="val"><CountUp to={rows("candles")} /></div></div>
        <div className="card"><div className="lbl">Backtest trades</div><div className="val"><CountUp to={rows("backtest_trades")} /></div></div>
        <div className="card"><div className="lbl">Paper trades</div><div className="val"><CountUp to={rows("paper_trades")} /></div></div>
        <div className="card"><div className="lbl">Data age</div><div className="val">{candleAge === undefined ? "-" : (candleAge / 86400).toFixed(1) + " d"}</div></div>
      </div>

      <div className="duo">
        <section className="card">
          <div className="h">Paper portfolio (simulated)</div>
          <div className="p">
            {rows("paper_trades") === 0
              ? "No paper trades recorded yet. No real funds are involved."
              : rows("paper_trades") + " simulated trades. No real funds are involved."}
          </div>
        </section>
        <section className="card">
          <div className="h">Research signal</div>
          <div className="p">
            {rows("signals")} signal on file. Backtest holdout results were negative before costs.
            No profitability is claimed.
          </div>
        </section>
      </div>

      <section className="card">
        <div className="h">Datasets</div>
        {sets.map((d) => (
          <div key={d.name} className="tr">
            <span>{d.name}</span>
            <span>{(d.rows ?? 0).toLocaleString()} rows, {age(d.file_age_seconds)}</span>
          </div>
        ))}
      </section>
    </div>
  );
}
