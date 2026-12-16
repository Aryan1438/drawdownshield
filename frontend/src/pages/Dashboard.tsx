import { useState } from "react";
import { Consistency, post, usd } from "../api";
import AccountStatus from "../components/AccountStatus";
import { loadSaved, SETTINGS } from "../storage";

type Journal = Consistency & { daily: Record<string, number> };

export default function Dashboard() {
  const [saved] = useState(() => loadSaved(SETTINGS));
  const initial = Number(saved.initial) > 0 ? Number(saved.initial) : 25000;
  // The 50% consistency rule applies to funded 2 Step Nano accounts only.
  const showConsistency = (saved.plan ?? "2step_nano") === "2step_nano" && (saved.stage ?? "funded") === "funded";
  const [j, setJ] = useState<Journal>();
  const [error, setError] = useState("");

  async function load(file?: File) {
    if (!file) return;
    setError("");
    try {
      setJ(await post<Journal>("/consistency", { csv: await file.text() }));
    } catch {
      setError("Could not read this file. Check the CSV and the backend.");
    }
  }

  const days = j ? Object.values(j.daily) : [];
  const wins = days.filter((d) => d > 0), losses = days.filter((d) => d < 0);
  const avg = (a: number[]) => (a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0);
  const curve = days.reduce<number[]>((a, d) => [...a, a[a.length - 1] + d], [initial]);
  const min = Math.min(...curve), span = Math.max(...curve) - min || 1;
  const points = curve.map((v, i) => `${(i / (curve.length - 1 || 1)) * 100},${38 - ((v - min) / span) * 36}`).join(" ");
  const cards = j && [
    ["Net P&L", usd(j.total)],
    ["Winning days", `${days.length ? Math.round((wins.length / days.length) * 100) : 0}%`],
    ["Avg win / loss day", `${usd(avg(wins))} / ${usd(Math.abs(avg(losses)))}`],
    ...(showConsistency ? [["Consistency", j.passes ? "Passing" : `${usd(j.profit_needed)} needed`]] : []),
  ];

  return (
    <>
      <h2>Dashboard</h2>
      <AccountStatus />
      <h3>Trading history</h3>
      <label>Journal CSV<input type="file" accept=".csv" onChange={(e) => load(e.target.files?.[0])} /></label>
      {error && <p className="bad" role="alert">{error}</p>}
      {cards && (
        <>
          <div className="cards">{cards.map(([k, v]) => <section key={k}><small>{k}</small><p className="stat">{v}</p></section>)}</div>
          <section>
            <small>Balance curve by trading day</small>
            <svg viewBox="0 0 100 40" preserveAspectRatio="none"><polyline points={points} /></svg>
          </section>
        </>
      )}
    </>
  );
}
