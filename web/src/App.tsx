import { useState } from "react";
import Overview from "./Overview";
import Performance from "./Performance";

export default function App() {
  const [tab, setTab] = useState<"overview" | "performance">("overview");
  const btn = (t: "overview" | "performance", label: string) => (
    <button onClick={() => setTab(t)} style={{
      flex: 1, padding: "10px 0", border: "none", cursor: "pointer",
      background: tab === t ? "#10b981" : "#112240",
      color: tab === t ? "#000" : "#e6f1ff", fontSize: 14 }}>{label}</button>
  );
  return (
    <div style={{ background: "#0a1628", minHeight: "100vh" }}>
      <div style={{ display: "flex", maxWidth: 640, margin: "0 auto" }}>
        {btn("overview", "Overview")}
        {btn("performance", "Performance")}
      </div>
      {tab === "overview" ? <Overview /> : (
        <div style={{ maxWidth: 640, margin: "0 auto", padding: 14,
          color: "#e6f1ff", fontFamily: "system-ui, sans-serif" }}>
          <Performance />
        </div>
      )}
    </div>
  );
}
