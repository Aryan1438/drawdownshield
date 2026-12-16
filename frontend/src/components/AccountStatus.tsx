import { FormEvent, useRef, useState } from "react";
import { post, Risk, usd } from "../api";
import { loadReset, rememberReset } from "../resetStore";
import { loadSaved, PLANS, save, SETTINGS } from "../storage";
import BridgeButton from "./BridgeButton";
import FloorGauge from "./FloorGauge";

const numbers = [
  ["balance", "Balance"],
  ["equity", "Equity"],
  ["reset_balance", "Balance at daily reset"],
  ["reset_equity", "Equity at daily reset"],
] as const;

type Result = { risk: Risk; equity: number; initial: number };

export default function AccountStatus() {
  const [saved] = useState(() => loadSaved(SETTINGS));
  const [restored] = useState(() => loadReset());
  const [plan, setPlan] = useState(PLANS.includes(saved.plan) ? saved.plan : "2step_nano");
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  const requestId = useRef(0);
  const formRef = useRef<HTMLFormElement>(null);

  function invalidate() {
    requestId.current += 1;
    setResult(undefined);
  }

  function onFormChange(event: FormEvent<HTMLFormElement>) {
    invalidate();
    const data = new FormData(event.currentTarget);
    const values: Record<string, string> = {};
    for (const name of ["plan", "stage", "initial"]) {
      const value = data.get(name);
      if (typeof value === "string" && value !== "") values[name] = value;
    }
    save(SETTINGS, values);
    rememberReset(data);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    const request = ++requestId.current;
    setError("");
    try {
      const risk = await post<Risk>("/risk", body);
      if (requestId.current === request) {
        setResult({ risk, equity: Number(body.equity), initial: Number(body.initial) });
      }
    } catch {
      if (requestId.current === request) {
        setResult(undefined);
        setError("Could not calculate. Check the values and the backend server.");
      }
    }
  }

  const row = (label: string, value: string) => (
    <div className="guard-metric" key={label}><span>{label}</span><strong>{value}</strong></div>
  );

  return (
    <section>
      <h3>Account status</h3>
      <form ref={formRef} onSubmit={submit} onChange={onFormChange}>
        <label>Plan
          <select name="plan" value={plan} onChange={(e) => setPlan(e.target.value)}>
            <option value="2step_nano">2 Step Nano</option>
            <option value="2step">2 Step Standard</option>
            <option value="1step">1 Step Standard</option>
          </select>
        </label>
        <label>Stage
          <select name="stage" defaultValue={saved.stage ?? "funded"}>
            <option value="funded">Funded</option>
            <option value="phase1">Phase 1</option>
            {plan !== "1step" && <option value="phase2">Phase 2</option>}
          </select>
        </label>
        <label>Initial balance
          <input name="initial" type="number" min="0.01" step="0.01" required defaultValue={saved.initial ?? 25000} />
        </label>
        {plan === "1step" && (
          <label>Highest closed balance
            <input name="high_closed" type="number" min="0.01" step="0.01" required />
          </label>
        )}
        {numbers.map(([name, label]) => (
          <label key={name}>{label}
            <input name={name} type="number" step="0.01" required
              defaultValue={name === "reset_balance" ? restored?.balance : name === "reset_equity" ? restored?.equity : undefined} />
          </label>
        ))}
        <button>Check status</button>
        <BridgeButton formRef={formRef} onFilled={invalidate} />
        {restored && <p>Daily reset values restored from earlier today. They expire at 5 PM New York.</p>}
      </form>
      {error && <p role="alert" className="bad">{error}</p>}
      {result && (
        <>
          <FloorGauge {...result} />
          {row("Room above max floor", usd(result.risk.max_room))}
          {row("Room above daily floor", usd(result.risk.daily_room))}
          {result.risk.shield_room !== null && row("Room before the 2% shield", usd(result.risk.shield_room))}
          {result.risk.to_target !== null && row("Profit still needed for target", usd(result.risk.to_target))}
        </>
      )}
    </section>
  );
}
