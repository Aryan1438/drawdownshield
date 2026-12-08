import pandas as pd
from backend.app.data.candles import ticks_to_candles

BASE = 1_700_000_040_000  # exact minute boundary (ms)
MIN = 60_000


def make_ticks(rows):
    return pd.DataFrame(rows, columns=["trade_time_ms", "price", "qty"])


def test_ohlc_basic():
    t = make_ticks([
        (BASE + 1_000, 100, 1.0),
        (BASE + 2_000, 105, 2.0),
        (BASE + 3_000, 99, 1.0),
        (BASE + 4_000, 102, 1.0),
    ])
    c = ticks_to_candles(t, "1min")
    assert len(c) == 1
    r = c.iloc[0]
    assert (r["open"], r["high"], r["low"], r["close"]) == (100, 105, 99, 102)
    assert r["volume"] == 5.0 and r["trades"] == 4


def test_gap_is_filled_flat():
    t = make_ticks([(BASE + 1_000, 100, 1.0), (BASE + 2 * MIN + 1_000, 110, 1.0)])
    c = ticks_to_candles(t, "1min")
    assert len(c) == 3
    g = c.iloc[1]
    assert g["open"] == g["high"] == g["low"] == g["close"] == 100
    assert g["volume"] == 0 and g["trades"] == 0


def test_gap_not_filled_when_disabled():
    t = make_ticks([(BASE + 1_000, 100, 1.0), (BASE + 2 * MIN + 1_000, 110, 1.0)])
    c = ticks_to_candles(t, "1min", fill_gaps=False)
    assert c.iloc[1][["open", "high", "low", "close"]].isna().all()
