import { useState } from "react";
import { Consistency, post, usd } from "../api";

export default function ConsistencyPanel() {
  const [r, setR] = useState<Consistency>();
  const [error, setError] = useState("");

  async function load(file?: File) {
    if (!file) return;
    setR(undefined);
    setError("");
    try {
      setR(await post<Consistency>("/consistency", { csv: await file.text() }));
    } catch {
      setError("Could not read this file. Use the Blue Guardian journal export.");
    }
  }

  return (
    <section>
      <h2>50% consistency</h2>
      <label>Journal CSV<input type="file" accept=".csv" onChange={(e) => load(e.target.files?.[0])} /></label>
      {error && <p role="alert" className="bad">{error}</p>}
      {r && (
        <div aria-live="polite">
          <p className={r.passes ? "big" : "big bad"}>{r.passes ? "Passing" : usd(r.profit_needed)}</p>
          {!r.passes && <p>more profit needed</p>}
          <p>Total {usd(r.total)}. Best day {usd(r.best_day)}.</p>
        </div>
      )}
    </section>
  );
}
