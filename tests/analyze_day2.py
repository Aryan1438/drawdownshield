import pandas as pd
from backend.app.data.candles import ticks_to_candles

ticks = pd.read_csv("data/raw/ticks_btcusdt.csv")
c1 = ticks_to_candles(ticks, "1s")
c5 = ticks_to_candles(ticks, "5s")


def atr(c, n=5):
    prev_close = c["close"].shift(1)
    tr = pd.concat([
        c["high"] - c["low"],
        (c["high"] - prev_close).abs(),
        (c["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(n).mean()


atr1 = atr(c1, 5)
atr5 = atr(c5, 5)

print("=== SANITY ===")
print("ticks in csv:", len(ticks))
print("ticks in 1s bars:", c1["trades"].sum(), "| in 5s bars:", c5["trades"].sum())

print("\n=== BARS ===")
print("1s bars:", len(c1), "| gap-filled:", (c1["trades"] == 0).sum())
print("5s bars:", len(c5), "| gap-filled:", (c5["trades"] == 0).sum())

print("\n=== RANGE (high-low) ===")
r1 = c1["high"] - c1["low"]
r5 = c5["high"] - c5["low"]
print(f"1s  mean: {r1.mean():.3f}  median: {r1.median():.3f}  max: {r1.max():.2f}  max/median: {r1.max()/r1.median():.0f}x")
print(f"5s  mean: {r5.mean():.3f}  median: {r5.median():.3f}  max: {r5.max():.2f}  max/median: {r5.max()/r5.median():.0f}x")

print("\n=== ATR(5) on 1s bars ===")
print("max ATR:", round(atr1.max(), 2), "at", atr1.idxmax())
print(atr1.round(2).to_string())

print("\n=== 5s bars ===")
print(c5.round(2).to_string())
print("max ATR(5) on 5s:", round(atr5.max(), 2), "at", atr5.idxmax())

print(tr["2026-12-07 07:50:00":"2026-12-07 07:50:05"])