import { Risk, usd } from "../api";

type Props = { risk: Risk; equity: number; initial: number };

export default function FloorGauge({ risk, equity, initial }: Props) {
  const pad = initial * 0.01;
  const low = risk.max_floor - pad;
  const high = Math.max(initial * 1.02, equity, risk.daily_floor) + pad;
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
