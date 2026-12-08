import numpy as np
import pandas as pd
from backend.app.data.candles import ticks_to_candles, resample_candles
from backend.app.data.indicators import atr, true_range

ticks = pd.read_csv("data/raw/ticks_btcusdt_1h.csv")
c1 = ticks_to_candles(ticks, "1min")
c5_direct = ticks_to_candles(ticks, "5min")
c5_agg = resample_candles(c1, "5min")