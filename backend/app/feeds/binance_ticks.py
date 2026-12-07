import asyncio
import csv
import json
import time
from pathlib import Path

import websockets

URL = "wss://stream.binance.com:9443/ws/btcusdt@trade"
DURATION_SEC = 30
OUT = Path("data/raw/ticks_btcusdt.csv")


async def collect():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    start = time.time()
    n = 0
    async with websockets.connect(URL, ping_interval=20) as ws:
        with OUT.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["trade_time_ms", "trade_id", "price", "qty", "is_buyer_maker"])
            while time.time() - start < DURATION_SEC:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
                w.writerow([msg["T"], msg["t"], msg["p"], msg["q"], msg["m"]])
                n += 1
                if n % 20 == 0:
                    print(f"{n} ticks | last price {msg['p']}")
    print(f"Done. {n} ticks saved to {OUT}")


if __name__ == "__main__":
    asyncio.run(collect())
