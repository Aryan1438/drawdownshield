"""Live price and ATR from Binance public candles (no API key).
XAUUSD uses the XAUUSDT perpetual, which is close to, but not the same
as, your broker's spot gold quote."""
import json
import time
from urllib.request import urlopen

import pandas as pd

from .data.indicators import atr

SYMBOLS = {
    "XAUUSD": ("https://fapi.binance.com/fapi/v1/klines", "XAUUSDT", 100),
    "BTCUSD": ("https://api.binance.com/api/v3/klines", "BTCUSDT", 1),
}
INTERVALS = ("1m", "5m", "15m", "1h")
ATR_BARS = 14


def fetch_klines(url, symbol, interval):
    with urlopen(f"{url}?symbol={symbol}&interval={interval}&limit=50", timeout=10) as r:
        return json.load(r)


def summarise(klines, now_ms):
    """ATR uses closed candles only; price is the newest trade seen."""
    closed = [k for k in klines if k[6] < now_ms]
    if len(closed) < ATR_BARS + 1:
        raise ValueError("Not enough closed candles")
    candles = pd.DataFrame(
        [(float(k[2]), float(k[3]), float(k[4])) for k in closed],
        columns=["high", "low", "close"],
    )
    return {
        "price": float(klines[-1][4]),
        "atr": round(float(atr(candles, ATR_BARS).iloc[-1]), 2),
        "age_seconds": max(0, (now_ms - klines[-1][6]) // 1000),
    }


def snapshot(symbol, interval):
    url, source, contract_size = SYMBOLS[symbol]
    data = summarise(fetch_klines(url, source, interval), int(time.time() * 1000))
    return {**data, "source": source, "contract_size": contract_size}
