import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { getHealth, isDemo } from "./api";
import "./layout.css";

export type Tab = "overview" | "trade" | "performance";
const NAV: { id: Tab; label: string }[] = [
  { id: "overview", label: "Overview" },
  { id: "trade", label: "Trade" },
  { id: "performance", label: "Performance" },
];
const LOGO = "/afriplex-autotrader-logo.png";

export default function Layout(props: {
  tab: Tab; setTab: (t: Tab) => void; children: ReactNode;
}) {
  const [online, setOnline] = useState<boolean | null>(null);
  useEffect(() => {
    getHealth()
      .then((h) => setOnline(h.status === "ok" && h.live_trading === false))
      .catch(() => setOnline(false));
  }, []);

  const color = online === null ? "#8da2bb" : online ? "#10b981" : "#ef4444";
  const text = online === null ? "Connecting" : online ? (isDemo ? "Static demo" : "API connected") : "API offline";
  const status = (
    <span className="ax-status">
      <i className="ax-dot" style={{ background: color }} />{text}
    </span>
  );

  return (
    <div className="ax-root">
      <nav className="ax-side" aria-label="Main">
        <img className="ax-logo" src={LOGO} alt="Afriplex AutoTrader" />
        <div className="ax-sub" style={{ margin: "0 8px 14px" }}>Solana research, paper trading only</div>
        {NAV.map((n) => (
          <button key={n.id} className="ax-link" onClick={() => props.setTab(n.id)}
            aria-current={props.tab === n.id ? "page" : undefined}>{n.label}</button>
        ))}
        <div className="ax-sidefoot">{status}</div>
      </nav>
      <div>
        <div className="ax-top">
          <img className="ax-logo" src={LOGO} alt="" />
          <div className="ax-brand">
            <div className="ax-name">Afriplex AutoTrader</div>
            <div className="ax-sub">Solana research, paper only</div>
          </div>
          {status}
        </div>
        <div className="ax-main">{props.children}</div>
      </div>
      <nav className="ax-bottom" aria-label="Main">
        {NAV.map((n) => (
          <button key={n.id} className="ax-tab" onClick={() => props.setTab(n.id)}
            aria-current={props.tab === n.id ? "page" : undefined}>{n.label}</button>
        ))}
      </nav>
    </div>
  );
}
