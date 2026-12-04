import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { getHealth } from "./api";
import "./layout.css";

export type Tab = "overview" | "performance";
const NAV: { id: Tab; label: string }[] = [
  { id: "overview", label: "Overview" },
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

  const apiBg = online === null ? "#8aa0bd" : online ? "#10b981" : "#ef4444";
  const apiText = online === null ? "Connecting..." : online ? "API connected" : "API disconnected";

  return (
    <div className="ax-root">
      <nav className="ax-side" aria-label="Main">
        <img className="ax-logo" src={LOGO} alt="Afriplex AutoTrader" />
        {NAV.map((n) => (
          <button key={n.id} className="ax-link" onClick={() => props.setTab(n.id)}
            aria-current={props.tab === n.id ? "page" : undefined}>{n.label}</button>
        ))}
      </nav>
      <div>
        <header className="ax-top">
          <img className="ax-logo" src={LOGO} alt="" />
          <span className="ax-name">Afriplex AutoTrader</span>
        </header>
        <main className="ax-main">
          <div className="ax-pills">
            <span className="ax-pill">Solana</span>
            <span className="ax-pill">Research mode</span>
            <span className="ax-pill">Paper only</span>
            <span className="ax-pill ax-api" style={{ background: apiBg }}>{apiText}</span>
          </div>
          {props.children}
        </main>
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
