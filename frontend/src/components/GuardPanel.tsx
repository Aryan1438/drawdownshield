import { FormEvent, useRef, useState } from "react";
import { GuardResult, post, TodayStats, usd } from "../api";
import { loadReset, rememberReset } from "../resetStore";
import { loadSaved, PLANS, save, SETTINGS } from "../storage";
import BridgeButton from "./BridgeButton";
import MarketPanel from "./MarketPanel";

// Settings that rarely change. Balances and daily numbers are never saved,
// because a stale balance would give a wrong verdict.
const REMEMBERED = [
  "plan", "stage", "initial", "max_trades", "max_daily_loss", "max_consec_losses", "risk_per_trade",
];

const accountFields = [
  ["initial", "Initial balance", 25_000, "0.01"],
  ["balance", "Balance", 25_000, "0.01"],
  ["equity", "Equity", 25_000, "0.01"],
  ["reset_balance", "Balance at daily reset", 25_000, "0.01"],
  ["reset_equity", "Equity at daily reset", 25_000, "0.01"],
  ["stop_distance", "Stop distance", 5, "0.000001"],
  ["contract_size", "Contract size", 100, "0.000001"],
] as const;

const disciplineFields = [
  ["trades_today", "Trades taken today", 0, "1"],
  ["loss_today", "Loss today (USD)", 0, "0.01"],
  ["consecutive_losses", "Consecutive losses", 0, "1"],
  ["max_trades", "Max trades per day", 3, "1"],
  ["max_daily_loss", "Max daily loss (USD)", 300, "0.01"],
  ["max_consec_losses", "Max consecutive losses", 2, "1"],
  ["risk_per_trade", "Risk per trade (USD)", 100, "0.01"],
] as const;

export default function GuardPanel() {
  const [result, setResult] = useState<GuardResult>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [saved] = useState(() => loadSaved(SETTINGS));
  const [restored] = useState(() => loadReset());
  const initialValue = (name: string, value: number) =>
    name === "reset_balance" ? restored?.balance ?? value
    : name === "reset_equity" ? restored?.equity ?? value
    : saved[name] ?? value;
  const [plan, setPlan] = useState(PLANS.includes(saved.plan) ? saved.plan : "2step_nano");
  const requestId = useRef(0);
  const formRef = useRef<HTMLFormElement>(null);
  const [journalNote, setJournalNote] = useState("");

  function clearVerdict() {
    requestId.current += 1;
    setResult(undefined);
    setError("");
    setLoading(false);
  }

  function onFormChange(event: FormEvent<HTMLFormElement>) {
    clearVerdict();
    const data = new FormData(event.currentTarget);
    const values: Record<string, string> = {};
    for (const name of REMEMBERED) {
      const value = data.get(name);
      if (typeof value === "string" && value !== "") values[name] = value;
    }
    save(SETTINGS, values);
    rememberReset(data);
  }

  async function loadJournal(file?: File) {
    if (!file) return;
    setJournalNote("Reading journal...");
    try {
      const stats = await post<TodayStats>("/journal/today", { csv: await file.text() });
      for (const name of ["trades_today", "loss_today", "consecutive_losses"] as const) {
        const input = formRef.current?.elements.namedItem(name) as HTMLInputElement;
        input.value = String(stats[name]);
      }
      clearVerdict();
      const now = new Date();
      const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
        .map((n) => String(n).padStart(2, "0")).join("-");
      setJournalNote(
        (stats.exported.startsWith(today) ? "" : "This export is not from today. Download a new one. ") +
        `Filled from closed trades as of ${stats.exported}. Add any trades made since.`,
      );
    } catch {
      setJournalNote("Could not read this journal. Enter today's numbers by hand.");
    }
  }

  function useStop(stop: number, contractSize: number) {
    const set = (name: string, value: number) => {
      (formRef.current?.elements.namedItem(name) as HTMLInputElement).value = String(value);
    };
    set("stop_distance", stop);
    set("contract_size", contractSize);
    clearVerdict();
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    const request = ++requestId.current;
    setResult(undefined);
    setError("");
    setLoading(true);
    try {
      const response = await post<GuardResult>("/guard", body);
      if (requestId.current === request) setResult(response);
    } catch {
      if (requestId.current === request) {
        setError("Could not check this trade. Verify the values and backend connection.");
      }
    } finally {
      if (requestId.current === request) setLoading(false);
    }
  }

  return (
    <>
      <h2>Pre-trade guard</h2>
      <section className="guard-panel">
        <form ref={formRef} onSubmit={submit} onChange={onFormChange}>
          <MarketPanel onUse={useStop} />
          <fieldset className="guard-fields">
            <legend>Account &amp; trade</legend>
            <label>
              Plan
              <select name="plan" value={plan} onChange={(e) => setPlan(e.target.value)}>
                <option value="2step_nano">2 Step Nano</option>
                <option value="2step">2 Step Standard</option>
                <option value="1step">1 Step Standard</option>
              </select>
            </label>
            {plan === "1step" && (
              <label>
                Highest closed balance
                <input name="high_closed" type="number" min="0.01" step="0.01" required />
              </label>
            )}
            <label>
              Stage
              <select name="stage" defaultValue={saved.stage ?? "funded"}>
                <option value="funded">Funded</option>
                <option value="phase1">Phase 1</option>
                {plan !== "1step" && <option value="phase2">Phase 2</option>}
              </select>
            </label>
            {accountFields.map(([name, label, value, step]) => (
              <label key={name}>
                {label}
                <input
                  name={name}
                  type="number"
                  min={
                    name === "stop_distance" || name === "contract_size"
                      ? "0.000001"
                      : name === "equity"
                        ? undefined
                        : "0.01"
                  }
                  step={step}
                  defaultValue={initialValue(name, value)}
                  required
                />
              </label>
            ))}
            <BridgeButton formRef={formRef} onFilled={clearVerdict} />
            {restored && <p>Daily reset values restored from earlier today. They expire at 5 PM New York.</p>}
            <p>Plan, stage, initial balance and limits are remembered in this browser. Enter balances fresh each time.</p>
          </fieldset>
          <fieldset className="guard-fields">
            <legend>Daily limits</legend>
            <label>
              Journal CSV
              <input type="file" accept=".csv" onChange={(e) => loadJournal(e.target.files?.[0])} />
            </label>
            {journalNote && <p role="status">{journalNote}</p>}
            {disciplineFields.map(([name, label, value, step]) => (
              <label key={name}>
                {label}
                <input
                  name={name}
                  type="number"
                  min={
                    name === "trades_today" || name === "loss_today" || name === "consecutive_losses"
                                            ? "0"
                      : name === "max_trades" || name === "max_consec_losses"
                        ? "1"
                        : "0.01"
                  }
                  step={step}
                  defaultValue={initialValue(name, value)}
                  required
                />
              </label>
            ))}
          </fieldset>
          <button type="submit" disabled={loading}>
            {loading ? "Checking..." : "Check trade"}
          </button>
        </form>

        <div className="guard-result" aria-live="polite">
          {loading && <p className="guard-status">Checking your trade...</p>}
          {error && <p className="guard-error" role="alert">{error}</p>}
          {result && (
            <div className={`guard-outcome ${result.decision.toLowerCase()}`}>
              <span className="guard-label">Decision</span>
              <p className="guard-decision">{result.decision}</p>
              <div className="guard-metric">
                <span>Position size</span>
                <strong>{result.lots.toFixed(2)} lots</strong>
              </div>
                            <div className="guard-metric">
                <span>Risk budget ({result.binding})</span>
                <strong>{usd(result.budget)}</strong>
              </div>
              <div className="guard-metric">
                <span>Real risk at stop</span>
                <strong>{usd(result.risk_usd)}</strong>
              </div>
              <div className="guard-metric">
                <span>Buffer after stop-out</span>
                <strong>{usd(result.buffer_after)}</strong>
              </div>
              {result.reasons.length > 0 && (
                <ul className="guard-reasons">
                  {result.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                </ul>
              )}
              {result.warnings.length > 0 && (
                <ul className="guard-warnings">
                  {result.warnings.map((w) => <li key={w}>{w}</li>)}
                </ul>
              )}
              {result.decision === "ALLOW" && (
                <p className="guard-clear">All configured limits are within bounds.</p>
              )}
              {result.decision === "WARN" && (
                <p className="guard-warnings">Some configured limits are approaching their bounds.</p>
              )}
              {result.decision === "BLOCK" && (
                <p className="guard-error">One or more configured limits have been exceeded.</p>
              )}
            </div>
          )}
          {!loading && !error && !result && (
            <p className="guard-placeholder">Enter the account and trade details, then check before placing the order.</p>
          )}
        </div>
      </section>
    </>
  );
}
