import { useEffect, useState } from "react";
import { getDataset, getDatasets, getHealth } from "./api";
import type { DatasetMeta, Row } from "./api";

const C = { bg: "#0a1628", card: "#112240", line: "#1e3a5f",
  text: "#e6f1ff", mute: "#8aa0bd", green: "#10b981", amber: "#f59e0b", red: "#ef4444" };

function age(s?: number) {
  if (s === undefined) return "unknown";
  if (s < 3600) return Math.round(s / 60) + " min old";
  if (s < 86400) return Math.round(s / 3600) + " h old";
  return (s / 86400).toFixed(1) + " days old";
}

function Spark({ values }: { values: number[] }) {
  if (values.length < 2) return <div style={{ color: C.mute }}>No candle data.</div>;
  const min = Math.min(...values), max = Math.max(...values);
  const pts = values.map((v, i) =>
    (i / (values.length - 1)) * 300 + "," + (80 - ((v - min) / (max - min || 1)) * 76 - 2)
  ).join(" ");
  return (
    <svg viewBox="0 0 300 80" style={{ width: "100%", height: 90 }}>
      <polyline points={pts} fill="none" stroke={C.green} strokeWidth="1.5" />
    </svg>
  );
}

const card = { background: C.card, border: "1px solid " + C.line,
  borderRadius: 12, padding: 14, marginBottom: 12 } as const;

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
  const fmt = (r?: Row) => (r ? new Date(Number(r.open_time)).toISOString().slice(0, 16) + " UTC" : "-");
  const rows = (n: string) => sets.find((d) => d.name === n)?.rows ?? 0;
  const staleCandles = (sets.find((d) => d.name === "candles")?.file_age_seconds ?? 0) > 3600;

  return (
    <div style={{ background: C.bg, color: C.text, minHeight: "100vh", padding: 14,
      fontFamily: "system-ui, sans-serif", maxWidth: 640, margin: "0 auto" }}>
      <h2 style={{ margin: "4px 0 10px" }}>Afriplex AutoTrader</h2>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 12, fontSize: 12 }}>
        {["Solana", "Research mode", "Paper only"].map((t) => (
          <span key={t} style={{ border: "1px solid " + C.line, borderRadius: 99, padding: "3px 10px" }}>{t}</span>
        ))}
        <span style={{ borderRadius: 99, padding: "3px 10px", color: "#000",
          background: online === null ? C.mute : online ? C.green : C.red }}>
          {online === null ? "Connecting..." : online ? "API connected" : "API disconnected"}
        </span>
      </div>

      {online === false && (
        <div style={{ ...card, borderColor: C.red }}>
          Cannot reach the API at 127.0.0.1:8000. Start it with <code>python web/api/server.py</code>. No data is shown.
        </div>
      )}

      <div style={card}>
        <div style={{ color: C.mute, fontSize: 12 }}>SOL-USD, 5-minute candles (last {closes.length})</div>
        <Spark values={closes} />
        <div style={{ fontSize: 12, color: C.mute }}>{fmt(first)} to {fmt(last)}</div>
        <div style={{ fontSize: 12, color: staleCandles ? C.amber : C.green, marginTop: 4 }}>
          Historical snapshot, not live. {staleCandles ? "Data is stale." : "Data is recent."}
        </div>
        <div style={{ fontSize: 12, color: C.amber, marginTop: 4 }}>
          Data quality: volume is 0 in this dataset, so no volume chart is shown.
        </div>
      </div>

      <div style={card}>
        <div style={{ fontWeight: 600 }}>Paper portfolio (simulated)</div>
        {rows("paper_trades") === 0
          ? <div style={{ color: C.mute, marginTop: 6 }}>No paper trades recorded yet. No real funds are involved.</div>
          : <div style={{ marginTop: 6 }}>{rows("paper_trades")} simulated trades.</div>}
      </div>

      <div style={card}>
        <div style={{ fontWeight: 600 }}>Research signal</div>
        <div style={{ color: C.mute, marginTop: 6 }}>
          {rows("signals")} signal row(s) and {rows("backtest_trades")} backtest trades on file.
          Performance views must show holdout results and costs. No profitability is claimed.
        </div>
      </div>

      <div style={card}>
        <div style={{ fontWeight: 600, marginBottom: 6 }}>Datasets</div>
        {sets.map((d) => (
          <div key={d.name} style={{ display: "flex", justifyContent: "space-between",
            fontSize: 13, padding: "4px 0", borderTop: "1px solid " + C.line }}>
            <span>{d.name}</span>
            <span style={{ color: C.mute }}>{d.rows ?? 0} rows, {age(d.file_age_seconds)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
