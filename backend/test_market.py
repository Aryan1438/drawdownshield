import pytest

from app.market import summarise


def candle(i, high, low, close):
    return [i * 1000, "0", str(high), str(low), str(close), "0", i * 1000 + 999]


def test_atr_ignores_the_unfinished_candle():
    klines = [candle(i, 102, 100, 101) for i in range(20)]
    klines.append(candle(20, 150, 100, 140))  # still forming
    result = summarise(klines, now_ms=20_500)
    assert result["atr"] == 2
    assert result["price"] == 140
    assert result["age_seconds"] == 0


def test_reports_how_old_a_stalled_feed_is():
    klines = [candle(i, 102, 100, 101) for i in range(20)]
    assert summarise(klines, now_ms=319_999)["age_seconds"] == 300


def test_needs_enough_candles():
    with pytest.raises(ValueError):
        summarise([candle(0, 2, 1, 1)], now_ms=10_000)
