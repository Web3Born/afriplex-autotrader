import { useEffect, useState } from "react";
import { getDataset } from "./api";
import type { Row } from "./api";

const COSTS_BPS = [0, 10, 25, 50];
const ABOUT: Record<string, string> = {
  TRAIN: "Data used to build the strategy",
  HOLDOUT: "Untouched test data, the honest check",
};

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
  return { mean: n ? total / n : 0, win: n ? net.filter((x) => x > 0).length / n : 0, total, dd };
}
const tone = (v: number) => (v >= 0 ? "up" : "dn");

export default function Performance() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [err, setErr] = useState(false);

  useEffect(() => {
    getDataset("backtest_trades", 5000)
      .then((d) => setRows(d.rows))
      .catch(() => setErr(true));
  }, []);

  if (err) return <div className="alert err">API offline. No performance data shown.</div>;
  if (!rows) return <div className="card"><div className="p">Loading...</div></div>;

  const sorted = [...rows].sort((a, b) => a.signal_time.localeCompare(b.signal_time));
  const names = Array.from(new Set(sorted.map((r) => r.split)));
  names.sort((a, b) => (a === "TRAIN" ? -1 : b === "TRAIN" ? 1 : a.localeCompare(b)));

  return (
    <div>
      <div className="banner">
        <span><b>Read this first.</b> Historical backtest of {rows.length} trades on one SOL-USD
        dataset. It is not a forecast and no profitability is claimed. Returns are summed per-trade
        percentages at fixed size. Costs are assumptions applied to every trade, not measured fills.</span>
      </div>

      <div className="duo">
        {names.map((name) => {
          const part = sorted.filter((r) => r.split === name);
          const rets = part.map((r) => parseFloat(r.gross_return_pct)).filter((x) => !isNaN(x));
          return (
            <section key={name} className="card">
              <div className="h">{name}</div>
              <div className="p">
                {ABOUT[name] || "Test split"}. {rets.length} trades,{" "}
                {part[0]?.signal_time.slice(0, 10)} to {part[part.length - 1]?.signal_time.slice(0, 10)}.
              </div>
              <div className="scroll" style={{ marginTop: 8 }}>
                <table className="log">
                  <thead>
                    <tr><th>Cost</th><th>Avg %</th><th>Win</th><th>Total %</th><th>Max DD</th></tr>
                  </thead>
                  <tbody>
                    {COSTS_BPS.map((bps) => {
                      const m = metrics(rets, bps / 100);
                      return (
                        <tr key={bps}>
                          <td>{bps === 0 ? "Gross" : bps + " bps"}</td>
                          <td className={tone(m.mean)}>{m.mean.toFixed(3)}</td>
                          <td>{(m.win * 100).toFixed(0)}%</td>
                          <td className={tone(m.total)}>{m.total.toFixed(1)}</td>
                          <td>{m.dd.toFixed(1)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
