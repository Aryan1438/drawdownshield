import { Risk, usd } from "../api";

export default function FloorGauge({ risk, equity }: { risk: Risk; equity: number }) {
  const low = risk.max_floor - 250;
  const high = Math.max(25500, equity, risk.daily_floor) + 250;
  const pos = (v: number) => Math.min(100, Math.max(0, ((v - low) / (high - low)) * 100));
  const floor = Math.max(risk.daily_floor, risk.max_floor);

  return (
    <div aria-live="polite">
      <p className={risk.breached ? "big bad" : "big"}>{usd(risk.buffer)}</p>
      <p>{risk.breached ? "Limit breached. Stop trading." : `Room before the ${risk.binding} loss limit`}</p>
      <div className="bar">
        <div className="room" style={{ left: `${pos(floor)}%`, width: `${Math.max(0, pos(equity) - pos(floor))}%` }} />
        <div className="mark" style={{ left: `${pos(risk.max_floor)}%` }} />
        <div className="mark" style={{ left: `${pos(risk.daily_floor)}%` }} />
      </div>
      <p>Max floor {usd(risk.max_floor)}. Daily floor {usd(risk.daily_floor)}. Equity {usd(equity)}.</p>
    </div>
  );
}
