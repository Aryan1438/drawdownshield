"""Read-only MT5 bridge. Runs on your own PC and shows your balance and
equity to the DrawdownShield page at http://127.0.0.1:8765.

It never sends orders and never asks for a password. Log in to MT5 yourself
first. Your numbers stay on this PC: the page reads them straight from here."""
import argparse
import hashlib
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
PORT = 8765
# Pages allowed to read your numbers. Add your own domain here later.
ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173"}
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
POLL_SECONDS = 5
STALE_SECONDS = 30
CAPTURE_SECONDS = 600     # a reset value counts only if seen within 10 min of 5 PM New York
KEEP_DAYS = 10
MODES = {0: "demo", 1: "contest", 2: "real"}
STORE = Path(__file__).with_name("reset_snapshots.json")

DEAL_BUY, DEAL_SELL = 0, 1          # MT5 deal types (balance/credit rows are others)
CLOSING = {1, 2, 3}                 # DEAL_ENTRY_OUT, INOUT, OUT_BY


def shifted(now):
    """New York wall-clock time moved back 17 hours, so the day starts at 5 PM."""
    return now.astimezone(NY) - timedelta(hours=17)


def day_key(now):
    return shifted(now).date().isoformat()


def seconds_since_reset(now):
    t = shifted(now)
    return t.hour * 3600 + t.minute * 60 + t.second


def day_start_utc(now):
    """UTC moment of the last 5 PM New York."""
    t = shifted(now)
    midnight = t.replace(hour=0, minute=0, second=0, microsecond=0)
    return (midnight + timedelta(hours=17)).astimezone(timezone.utc)


def summarize_deals(deals, start_ts, offset_s=0):
    """Today's closed trades from MT5 deals. offset_s = broker server time minus UTC."""
    positions = {}
    for d in deals or ():
        if d.type not in (DEAL_BUY, DEAL_SELL):
            continue
        t = d.time - offset_s
        if t < start_ts:
            continue
        p = positions.setdefault(d.position_id, {"net": 0.0, "closed_at": None})
        p["net"] += d.profit + d.commission + d.swap + getattr(d, "fee", 0.0)
        if d.entry in CLOSING:
            p["closed_at"] = max(p["closed_at"] or 0, t)
    closed = sorted(
        (p for p in positions.values() if p["closed_at"] is not None),
        key=lambda p: p["closed_at"],
    )
    net = sum(p["net"] for p in closed)
    streak = 0
    for p in reversed(closed):
        if p["net"] < 0:
            streak += 1
        else:
            break
    return {
        "trades_today": len(closed),
        "loss_today": round(max(0.0, -net), 2),   # net closed loss, 0 if you are up
        "consecutive_losses": streak,
    }


def read_today(mt5, now, offset_hours):
    start = day_start_utc(now)
    deals = mt5.history_deals_get(start - timedelta(days=1), now + timedelta(days=1))
    if deals is None:
        return None
    return summarize_deals(deals, start.timestamp(), offset_hours * 3600)


class Tracker:
    """Keeps the latest account numbers and the values seen at 5 PM New York."""

    def __init__(self, store=None):
        self.store = store
        self.lock = threading.Lock()
        self.latest = None
        self.snapshots = {}
        if store:
            try:
                saved = json.loads(store.read_text())
                self.snapshots = {k: v for k, v in saved.items() if ":" in k}
            except (OSError, ValueError, AttributeError):
                pass

    def update(self, now, info, today=None):
        with self.lock:
            self.latest = {**info, "at": now, "today": today}
            key = f"{info['account']}:{day_key(now)}"
            if seconds_since_reset(now) < CAPTURE_SECONDS and key not in self.snapshots:
                self.snapshots[key] = {"balance": info["balance"], "equity": info["equity"]}
                for old in sorted(self.snapshots, key=lambda k: k.split(":")[1])[:-KEEP_DAYS]:
                    del self.snapshots[old]
                self._save()

    def _save(self):
        if self.store:
            try:
                self.store.write_text(json.dumps(self.snapshots))
            except OSError:
                pass

    def payload(self, now):
        with self.lock:
            if self.latest is None:
                return None
            latest = self.latest
            reset = self.snapshots.get(f"{latest['account']}:{day_key(now)}", {})
        age = (now - latest["at"]).total_seconds()
        return {
            "account": latest["account"],
            "server": latest["server"],
            "currency": latest["currency"],
            "mode": latest["mode"],
            "balance": latest["balance"],
            "equity": latest["equity"],
            "reset_balance": reset.get("balance"),
            "reset_equity": reset.get("equity"),
            "age_seconds": int(age),
            "stale": age > STALE_SECONDS,
            "today": latest.get("today"),
        }


def read_account(mt5):
    info = mt5.account_info()
    if info is None:
        return None
    # A short fingerprint, so the page can tell accounts apart without
    # ever seeing the login number.
    account = hashlib.sha256(f"{info.login}@{info.server}".encode()).hexdigest()[:12]
    return {
        "account": account,
        "balance": float(info.balance),
        "equity": float(info.equity),
        "server": info.server,
        "currency": info.currency,
        "mode": MODES.get(info.trade_mode, "unknown"),
    }


def make_handler(tracker, clock=lambda: datetime.now(timezone.utc)):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body=b"", content_type="application/json"):
            origin = self.headers.get("Origin")
            self.send_response(status)
            if origin in ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Access-Control-Allow-Methods", "GET")
                self.send_header("Vary", "Origin")
            self.send_header("Content-Type", content_type)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self):
            return self.headers.get("Host") in HOSTS

        def do_OPTIONS(self):
            self._send(204 if self._allowed() else 403)

        def do_GET(self):
            if not self._allowed():
                return self._send(403)
            if self.path != "/account":
                return self._send(404)
            data = tracker.payload(clock())
            if data is None:
                return self._send(503, b'{"error": "No data from MT5 yet"}')
            self._send(200, json.dumps(data).encode())

        def log_message(self, *args):
            pass

    return Handler


def poll(mt5, tracker, offset_hours=0):
    while True:
        try:
            info = read_account(mt5)
            if info:
                now = datetime.now(timezone.utc)
                tracker.update(now, info, read_today(mt5, now, offset_hours))
        except Exception as error:  # keep running if MT5 hiccups
            print("MT5 read failed:", error)
        time.sleep(POLL_SECONDS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", help="full path to terminal64.exe, if you have several MT5 installs")
    parser.add_argument("--server-offset", type=float, default=0,
                        help="broker server time minus UTC, in hours (e.g. 2 or 3)")
    args = parser.parse_args()
    try:
        import MetaTrader5 as mt5
    except ImportError:
        raise SystemExit("Run: pip install -r bridge/requirements.txt (Windows only)")
    if not (mt5.initialize(args.path) if args.path else mt5.initialize()):
        raise SystemExit(f"Could not connect to MT5. Open it and log in first. {mt5.last_error()}")
    tracker = Tracker(STORE)
    first = read_account(mt5)
    if first is None:
        raise SystemExit("MT5 is open but not logged in to an account.")
    print(f"Connected to {first['server']} ({first['mode']} account). Press Ctrl+C to stop.")
    threading.Thread(target=poll, args=(mt5, tracker, args.server_offset), daemon=True).start()
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(tracker)).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()