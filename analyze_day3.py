import pandas as pd, numpy as np
from scipy.stats import kurtosis


FILE = r"data\raw\ticks_btcusdt_1h.csv"
df = pd.read_csv(FILE)
df.index = pd.to_datetime(df["trade_time_ms"], unit="ms")
df = df.sort_index()
df["signed_qty"] = np.where(df["is_buyer_maker"], -df["qty"], df["qty"])  # +buy aggressor, -sell aggressor

# raw tick facts
print(f"trades: {len(df)}, unique ms: {df.index.nunique()}, "
      f"avg trades per ms-with-trades: {len(df)/df.index.nunique():.2f}")

def atr(c, n=14):
    pc = c["close"].shift()
    tr = pd.concat([c["high"]-c["low"], (c["high"]-pc).abs(), (c["low"]-pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()

rows = []
for tf in ["1s", "5s", "15s", "30s", "1min"]:
    c = df["price"].resample(tf).ohlc().dropna()
    c["vol"] = df["qty"].resample(tf).sum().reindex(c.index)
    c["imb"] = df["signed_qty"].resample(tf).sum().reindex(c.index)
    r = np.log(c["close"]).diff().dropna()
    a = atr(c).dropna()
    rows.append({
        "tf": tf, "bars": len(c),
        "atr_mean": a.mean(),
        "atr_pct": (a / c["close"].loc[a.index]).mean() * 100,
        "ret_std": r.std(),
        "ret_kurt": kurtosis(r),
        "lag1_ac": r.autocorr(1),
        "imb_ret_corr": c["imb"].iloc[1:].corr(r),   # same-bar imbalance vs return
    })

out = pd.DataFrame(rows).set_index("tf")
pd.set_option("display.float_format", "{:.6f}".format)
print(out)
out.to_csv("day3_results.csv")

