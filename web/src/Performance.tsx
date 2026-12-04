import { useEffect, useState } from "react";
import { getDataset } from "./api";
import type { Row } from "./api";

const C = { bg: "#0a1628", card: "#112240", line: "#1e3a5f",
  text: "#e6f1ff", mute: "#8aa0bd", green: "#10b981", amber: "#f59e0b", red: "#ef4444" };
const COSTS_BPS = [0, 10, 25, 50];

function metrics(rets: number[], costPct: number) {
  const net = rets.map((x) => x - costPct);
  const n = net.length;
  const total = net.reduce((a, b) => a + b, 0);
  let cum = 0, peak = 0, dd = 0;
  for (const x of net) {
    cum += x;
    if (cum > peak) peak = cum;
    if (peak - cum > dd) dd = peak - cum;
  }
  return { n, mean: n ? total / n : 0,
    win: n ? net.filter((x) => x > 0).length / n : 0, total, dd };
}

const box = { background: C.card, border: "1px solid " + C.line,
  borderRadius: 12, padding: 14, marginBottom: 12 } as const;
const cell = { padding: "5px 4px", textAlign: "right" } as const;
const col = (v: number) => (v >= 0 ? C.green : C.red);

export default function Performance() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [err, setErr] = useState(false);

  useEffect(() => {
    getDataset("backtest_trades", 5000)
      .then((d) => setRows(d.rows))
      .catch(() => setErr(true));
  }, []);

  if (err) return <div style={{ ...box, borderColor: C.red }}>API disconnected. No performance data shown.</div>;
  if (!rows) return <div style={{ color: C.mute }}>Loading...</div>;

  const sorted = [...rows].sort((a, b) => a.signal_time.localeCompare(b.signal_time));
  const names = Array.from(new Set(sorted.map((r) => r.split)));
  names.sort((a, b) => (a === "TRAIN" ? -1 : b === "TRAIN" ? 1 : a.localeCompare(b)));

  return (
    <div>
      <div style={{ ...box, borderColor: C.amber }}>
        <div style={{ fontWeight: 600 }}>Read this first</div>
        <div style={{ color: C.mute, fontSize: 13, marginTop: 6 }}>
          Historical backtest on {rows.length} trades from one SOL-USD dataset. Not a forecast,
          and no profitability is claimed. Holdout results are the honest test; the model was
          not tuned on them. Returns below are the sum of per-trade percentages (fixed size,
          no compounding). Costs are assumptions applied per trade, not measured fills.
        </div>
      </div>

      {names.map((name) => {
        const part = sorted.filter((r) => r.split === name);
        const rets = part.map((r) => parseFloat(r.gross_return_pct)).filter((x) => !isNaN(x));
        return (
          <div key={name} style={box}>
            <div style={{ fontWeight: 600 }}>{name} ({rets.length} trades)</div>
            <div style={{ color: C.mute, fontSize: 12, margin: "4px 0 8px" }}>
              {part[0]?.signal_time.slice(0, 10)} to {part[part.length - 1]?.signal_time.slice(0, 10)}
            </div>
            <table style={{ width: "100%", fontSize: 13, borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ color: C.mute }}>
                  <th style={{ ...cell, textAlign: "left" }}>Cost</th>
                  <th style={cell}>Avg %</th>
                  <th style={cell}>Win</th>
                  <th style={cell}>Total %</th>
                  <th style={cell}>Max DD</th>
                </tr>
              </thead>
              <tbody>
                {COSTS_BPS.map((bps) => {
                  const m = metrics(rets, bps / 100);
                  return (
                    <tr key={bps} style={{ borderTop: "1px solid " + C.line }}>
                      <td style={{ ...cell, textAlign: "left" }}>{bps === 0 ? "Gross" : bps + " bps"}</td>
                      <td style={{ ...cell, color: col(m.mean) }}>{m.mean.toFixed(3)}</td>
                      <td style={cell}>{(m.win * 100).toFixed(0)}%</td>
                      <td style={{ ...cell, color: col(m.total) }}>{m.total.toFixed(1)}</td>
                      <td style={cell}>{m.dd.toFixed(1)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
}
