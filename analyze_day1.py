import pandas as pd

df = pd.read_csv("data/raw/ticks_btcusdt.csv")
df["t"] = pd.to_datetime(df["trade_time_ms"], unit="ms")
p = df["price"]

span = (df["t"].iloc[-1] - df["t"].iloc[0]).total_seconds()
per_ms = df.groupby("trade_time_ms").size()
changed = (p.diff().fillna(0) != 0).mean()

print("=== BASIC ===")
print(f"rows: {len(df)}")
print(f"time span (s): {span:.2f}")
print(f"ticks/sec (by timestamps): {len(df)/span:.2f}")

print("\n=== PRICE ===")
print(f"first: {p.iloc[0]}  last: {p.iloc[-1]}  net move: {p.iloc[-1]-p.iloc[0]:.2f}")
print(f"min: {p.min()}  max: {p.max()}  range: {p.max()-p.min():.2f}")
print(f"unique prices: {p.nunique()}")
print(f"% ticks where price changed: {changed*100:.1f}%")

print("\n=== CLUSTERING ===")
print(f"unique timestamps (ms): {per_ms.shape[0]}")
print(f"avg rows per timestamp: {per_ms.mean():.2f}")
print(f"max rows in one ms: {per_ms.max()} at {pd.to_datetime(per_ms.idxmax(), unit='ms')}")

print("\n=== FLOW ===")
buy = df.loc[~df["is_buyer_maker"], "qty"].sum()
sell = df.loc[df["is_buyer_maker"], "qty"].sum()
print(f"aggressive buy qty: {buy:.4f}  aggressive sell qty: {sell:.4f}")

print("\n=== 1-SECOND BARS ===")
bars = df.set_index("t")["price"].resample("1s").ohlc()
bars["range"] = bars["high"] - bars["low"]
print(bars.round(2).to_string())
print(f"\nbiggest 1s range: {bars['range'].max():.2f} at {bars['range'].idxmax()}")