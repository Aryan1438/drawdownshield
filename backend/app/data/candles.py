import pandas as pd


def ticks_to_candles(ticks: pd.DataFrame, timeframe: str = "1min",
                     fill_gaps: bool = True) -> pd.DataFrame:
    """Ticks (trade_time_ms, price, qty) -> OHLCV candles, UTC index."""
    df = ticks.copy()
    df["t"] = pd.to_datetime(df["trade_time_ms"], unit="ms", utc=True)
    df = df.set_index("t").sort_index()

    out = df["price"].resample(timeframe).ohlc()
    out["volume"] = df["qty"].resample(timeframe).sum()
    out["trades"] = df["price"].resample(timeframe).count()

    if fill_gaps:
        prev_close = out["close"].ffill()
        empty = out["open"].isna()
        for col in ["open", "high", "low", "close"]:
            out.loc[empty, col] = prev_close[empty]
    return out


def resample_candles(candles: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Aggregate base candles (e.g. 1m) into a higher timeframe."""
    return candles.resample(timeframe).agg({
        "open": "first", "high": "max", "low": "min",
        "close": "last", "volume": "sum", "trades": "sum",
    })
