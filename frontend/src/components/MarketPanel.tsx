import { useRef, useState } from "react";
import { get, Market, usd } from "../api";
import { loadSaved, save } from "../storage";

const KEY = "drawdownshield.market";
const SYMBOLS = ["XAUUSD", "BTCUSD"];
const CANDLES = ["1m", "5m", "15m", "1h"];

type Props = { onUse: (stop: number, contractSize: number) => void };

export default function MarketPanel({ onUse }: Props) {
  const [saved] = useState(() => loadSaved(KEY));
  const [symbol, setSymbol] = useState(SYMBOLS.includes(saved.symbol) ? saved.symbol : "XAUUSD");
  const [interval, setInterval] = useState(CANDLES.includes(saved.interval) ? saved.interval : "5m");
  const [multiple, setMultiple] = useState(Number(saved.multiple) > 0 ? Number(saved.multiple) : 1.5);
  const [market, setMarket] = useState<Market>();
  const [note, setNote] = useState("");
  const latest = useRef(0);

  function reset() {
    latest.current += 1;
    setMarket(undefined);
    setNote("");
  }

  async function load() {
    reset();
    const request = latest.current;
    setNote("Fetching price...");
    try {
      const data = await get<Market>(`/market/${symbol}?interval=${interval}`);
      if (request !== latest.current) return;
      setMarket(data);
      setNote("");
    } catch {
      if (request === latest.current) setNote("No live price right now. Enter your stop distance by hand.");
    }
  }

  const stop = market ? Math.round(market.atr * multiple * 100) / 100 : 0;

  return (
    <fieldset className="guard-fields">
      <legend>Live market</legend>
      <label>
        Symbol
        <select value={symbol} onChange={(e) => { setSymbol(e.target.value); save(KEY, { symbol: e.target.value }); reset(); }}>
          <option>XAUUSD</option>
          <option>BTCUSD</option>
        </select>
      </label>
      <label>
        Candle
        <select value={interval} onChange={(e) => { setInterval(e.target.value); save(KEY, { interval: e.target.value }); reset(); }}>
          <option>1m</option><option>5m</option><option>15m</option><option>1h</option>
        </select>
      </label>
      <label>
        Stop as multiple of ATR
        <input type="number" min="0.1" step="0.1" value={multiple}
          onChange={(e) => { setMultiple(Number(e.target.value)); if (Number(e.target.value) > 0) save(KEY, { multiple: e.target.value }); }} />
      </label>
      <button type="button" onClick={load}>Get live price</button>
      {note && <p role="status">{note}</p>}
      {market && (
        <>
          <p role="status">
            {market.source} {usd(market.price)}, ATR {market.atr}. Suggested stop distance {stop}.
            {market.age_seconds > 120 && " This price is stale."}
          </p>
          <button type="button" disabled={stop <= 0} onClick={() => onUse(stop, market.contract_size)}>
            Use this stop
          </button>
        </>
      )}
    </fieldset>
  );
}
