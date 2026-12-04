import { useState } from "react";
import Layout from "./Layout";
import type { Tab } from "./Layout";
import Overview from "./Overview";
import Performance from "./Performance";

export default function App() {
  const [tab, setTab] = useState<Tab>("overview");
  return (
    <Layout tab={tab} setTab={setTab}>
      <div key={tab} className="ax-view">
        {tab === "overview" ? <Overview /> : <Performance />}
      </div>
    </Layout>
  );
}
