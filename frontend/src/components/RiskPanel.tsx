import { FormEvent, useState } from "react";
import { post, Risk } from "../api";
import FloorGauge from "./FloorGauge";

const fields = [
  ["balance", "Balance"], ["equity", "Equity"],
  ["reset_balance", "Balance at last reset"], ["reset_equity", "Equity at last reset"],
];

export default function RiskPanel() {
  const [result, setResult] = useState<{ risk: Risk; equity: number }>();
  const [error, setError] = useState("");

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    setError("");
    try {
      setResult({ risk: await post<Risk>("/risk", data), equity: Number(data.equity) });
    } catch {
      setResult(undefined);
      setError("Could not calculate. Check the values and the backend server.");
    }
  }

  return (
    <section>
      <h2>Live risk</h2>
      <form onSubmit={submit} onChange={() => setResult(undefined)}>
        <label>Stage
          <select name="stage" defaultValue="funded">
            <option value="funded">Funded</option>
            <option value="phase1">Phase 1</option>
            <option value="phase2">Phase 2</option>
          </select>
        </label>
        {fields.map(([name, label]) => (
          <label key={name}>{label}<input name={name} type="number" step="0.01" required /></label>
        ))}
        <button>Check risk</button>
      </form>
      {error && <p role="alert" className="bad">{error}</p>}
      {result && <FloorGauge {...result} />}
    </section>
  );
}
