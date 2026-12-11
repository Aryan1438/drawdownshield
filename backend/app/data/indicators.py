import pandas as pd


def true_range(c: pd.DataFrame) -> pd.Series:
    prev_close = c["close"].shift(1)
    return pd.concat([
        c["high"] - c["low"],
        (c["high"] - prev_close).abs(),
        (c["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)


def atr(c: pd.DataFrame, n: int = 14) -> pd.Series:
    return true_range(c).rolling(n).mean()
