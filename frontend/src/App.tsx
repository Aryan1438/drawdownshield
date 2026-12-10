import RiskPanel from "./components/RiskPanel";
import ConsistencyPanel from "./components/ConsistencyPanel";

export default function App() {
  return (
    <>
      <header><h1>DrawdownShield</h1><span>Blue Guardian 25k, 2 Step Nano</span></header>
      <main><RiskPanel /><ConsistencyPanel /></main>
    </>
  );
}
