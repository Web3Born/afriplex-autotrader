import { useCallback, useEffect, useState } from "react";
import { getPaperState, placeOrder, resetPaper, isDemo } from "./api";
import type { PaperState } from "./api";
import Replay from "./Replay";

const usd = (n: number) =>
  (n < 0 ? "-$" : "$") +
  Math.abs(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const tone = (n: number) => (n > 0.005 ? "up" : n < -0.005 ? "dn" : "");

export default function Trade() {
  const [st, setSt] = useState<PaperState | null>(null);
  const [err, setErr] = useState("");
  const [side, setSide] = useState<"BUY" | "SELL">("BUY");
  const [size, setSize] = useState("1000");
  const [fee, setFee] = useState("10");
  const [slip, setSlip] = useState("10");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);

  const load = useCallback(() => {
    getPaperState()
      .then((s) => { setSt(s); setErr(""); })
      .catch(() => setErr("API offline. Start the server to use the paper account."));
  }, []);
  useEffect(() => { load(); }, [load]);

  const quick = (p: number) => {
    if (!st) return;
    const base = side === "BUY" ? st.cash : st.qty * st.mark_price;
    setSize((Math.floor(base * p * 100) / 100).toString());
  };

  async function submit(all: boolean) {
    setBusy(true);
    setMsg(null);
    try {
      const r = await placeOrder({
        side, size_usd: Number(size), fee_bps: Number(fee), slip_bps: Number(slip), all,
      });
      setMsg({
        ok: true,
        text: "Simulated " + side.toLowerCase() + " filled: " + r.qty.toFixed(4) +
          " SOL at " + usd(r.fill_price) + ", fee " + usd(r.fee) + ".",
      });
      load();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : "Order failed" });
    } finally {
      setBusy(false);
    }
  }

  async function doReset() {
    try {
      await resetPaper();
      setConfirmReset(false);
      setMsg({ ok: true, text: isDemo ? "Account reset." : "Account reset. The old ledger was saved as a backup file." });
      load();
    } catch {
      setMsg({ ok: false, text: "Reset failed." });
    }
  }

  return (
    <div>
      <div className="banner">
        <span><b>Simulation only.</b> No real funds, no wallet, no live orders.
        Prices come from a historical snapshot ({st ? st.price_source : "loading"}), not the live market.</span>
      </div>
      {err && <div className="alert err">{err}</div>}

      {st && (
        <div className="kpis">
          <div className="card"><div className="lbl">Equity</div><div className="val">{usd(st.equity)}</div></div>
          <div className="card"><div className="lbl">Cash</div><div className="val">{usd(st.cash)}</div></div>
          <div className="card"><div className="lbl">Unrealized P&amp;L</div><div className={"val " + tone(st.unrealized)}>{usd(st.unrealized)}</div></div>
          <div className="card"><div className="lbl">Realized P&amp;L</div><div className={"val " + tone(st.realized)}>{usd(st.realized)}</div></div>
        </div>
      )}

      <section className="card">
        <div className="h">Simulated order</div>
        <div className="p">
          {st ? "Reference price " + usd(st.mark_price) + " per SOL. Holding " + st.qty.toFixed(4) +
            " SOL" + (st.qty > 0 ? " at an average " + usd(st.avg_entry) : "") + "."
            : "Loading account..."}
        </div>
        <div className="seg" role="group" aria-label="Order side">
          <button className={"buy " + (side === "BUY" ? "on" : "")} onClick={() => setSide("BUY")}>Buy</button>
          <button className={"sell " + (side === "SELL" ? "on" : "")} onClick={() => setSide("SELL")}>Sell</button>
        </div>
        <label className="fld"><span>Amount in simulated USD</span>
          <input className="inp" inputMode="decimal" value={size} onChange={(e) => setSize(e.target.value)} />
        </label>
        <div className="chips">
          {[0.25, 0.5, 0.75, 1].map((p) => (
            <button key={p} className="chip" onClick={() => quick(p)}>{p * 100}%</button>
          ))}
        </div>
        <div className="row2">
          <label className="fld"><span>Fee (bps)</span>
            <input className="inp" inputMode="decimal" value={fee} onChange={(e) => setFee(e.target.value)} />
          </label>
          <label className="fld"><span>Slippage (bps)</span>
            <input className="inp" inputMode="decimal" value={slip} onChange={(e) => setSlip(e.target.value)} />
          </label>
        </div>
        <button className={"btn " + (side === "SELL" ? "sell" : "")} disabled={busy || !st}
          onClick={() => submit(false)}>
          {busy ? "Placing..." : "Place simulated " + side.toLowerCase()}
        </button>
        {side === "SELL" && (
          <button className="btn ghost" disabled={busy || !st || st.qty <= 0} onClick={() => submit(true)}>
            Sell entire position
          </button>
        )}
        {msg && <div className={"msg " + (msg.ok ? "ok" : "bad")} role="status">{msg.text}</div>}
        <div className="p" style={{ marginTop: 10, fontSize: 12 }}>
          Fees and slippage are assumptions you set, not measured fills. Long-only spot simulation.
        </div>
      </section>

      <Replay />

      <section className="card">
        <div className="h">Trade log</div>
        {st && st.trades.length === 0 && <div className="p">No simulated trades yet.</div>}
        {st && st.trades.length > 0 && (
          <div className="scroll">
            <table className="log">
              <thead><tr><th>#</th><th>Side</th><th>Price</th><th>Qty</th><th>Fee</th></tr></thead>
              <tbody>
                {st.trades.map((t) => (
                  <tr key={t.id}>
                    <td>{t.id}</td>
                    <td className={t.side === "BUY" ? "up" : "dn"}>{t.side}</td>
                    <td>{usd(t.fill_price)}</td>
                    <td>{t.qty.toFixed(4)}</td>
                    <td>{usd(t.fee)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {st && st.trades.length > 0 && (
          confirmReset ? (
            <div className="row2">
              <button className="btn sell" onClick={doReset}>Confirm reset</button>
              <button className="btn ghost" onClick={() => setConfirmReset(false)}>Cancel</button>
            </div>
          ) : (
            <button className="btn ghost" onClick={() => setConfirmReset(true)}>Reset paper account</button>
          )
        )}
      </section>
    </div>
  );
}
