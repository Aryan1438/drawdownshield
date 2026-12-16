import json
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from types import SimpleNamespace

import mt5_bridge as b

INFO = {"account": "aaa", "balance": 25_000.0, "equity": 24_900.0, "server": "Demo-Server", "currency": "USD", "mode": "demo"}


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def test_day_starts_at_5pm_new_york_in_winter_and_summer():
    # December: New York is UTC-5, so 17:00 is 22:00 UTC.
    assert b.day_key(utc(2026, 12, 15, 21, 59)) == "2026-12-14"
    assert b.day_key(utc(2026, 12, 15, 22, 0)) == "2026-12-15"
    # July: New York is UTC-4, so 17:00 is 21:00 UTC.
    assert b.day_key(utc(2026, 7, 15, 20, 59)) == "2026-07-14"
    assert b.day_key(utc(2026, 7, 15, 21, 0)) == "2026-07-15"


def test_reset_values_are_kept_only_if_seen_at_the_reset():
    t = b.Tracker()
    t.update(utc(2026, 12, 15, 22, 2), INFO)                       # 2 min after reset
    t.update(utc(2026, 12, 15, 23, 0), {**INFO, "equity": 24_000})
    p = t.payload(utc(2026, 12, 15, 23, 0))
    assert (p["reset_balance"], p["reset_equity"]) == (25_000, 24_900)
    assert p["equity"] == 24_000


def test_bridge_started_late_has_no_reset_values():
    t = b.Tracker()
    t.update(utc(2026, 12, 15, 23, 30), INFO)
    p = t.payload(utc(2026, 12, 15, 23, 30))
    assert p["reset_balance"] is None and p["reset_equity"] is None


def test_yesterdays_reset_is_not_used_today():
    t = b.Tracker()
    t.update(utc(2026, 12, 15, 22, 1), INFO)
    assert t.payload(utc(2026, 12, 16, 22, 5))["reset_balance"] is None


def test_old_data_is_marked_stale():
    t = b.Tracker()
    t.update(utc(2026, 12, 15, 10, 0), INFO)
    assert not t.payload(utc(2026, 12, 15, 10, 0, 20))["stale"]
    assert t.payload(utc(2026, 12, 15, 10, 1))["stale"]


def test_snapshots_survive_a_restart_and_are_trimmed(tmp_path):
    store = tmp_path / "s.json"
    t = b.Tracker(store)
    for day in range(1, 15):
        t.update(utc(2026, 12, day, 22, 1), INFO)
    assert len(json.loads(store.read_text())) == b.KEEP_DAYS
    assert b.Tracker(store).snapshots == t.snapshots


def test_read_account_maps_the_mt5_fields():
    mt5 = SimpleNamespace(account_info=lambda: SimpleNamespace(
        login=123, balance=1, equity=2, server="S", currency="USD", trade_mode=2))
    result = b.read_account(mt5)
    assert result.pop("account") and "123" not in str(result)
    assert result == {"balance": 1.0, "equity": 2.0, "server": "S", "currency": "USD", "mode": "real"}
    assert b.read_account(SimpleNamespace(account_info=lambda: None)) is None


def serve(tracker, now):
    server = ThreadingHTTPServer(("127.0.0.1", 0), b.make_handler(tracker, clock=lambda: now))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def get(server, headers):
    port = server.server_address[1]
    req = urllib.request.Request(f"http://127.0.0.1:{port}/account", headers=headers)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, dict(r.headers), json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), None


def test_http_serves_numbers_only_to_the_allowed_page_and_host():
    now = utc(2026, 12, 15, 23, 0)
    t = b.Tracker()
    t.update(now, INFO)
    server = serve(t, now)
    try:
        host = {"Host": f"127.0.0.1:{b.PORT}"}
        status, headers, body = get(server, {**host, "Origin": "http://localhost:5173"})
        assert status == 200 and body["balance"] == 25_000
        assert headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
        _, headers, _ = get(server, {**host, "Origin": "https://evil.example"})
        assert "Access-Control-Allow-Origin" not in headers
        assert get(server, {"Host": "evil.example"})[0] == 403   # DNS rebinding
    finally:
        server.shutdown()


def test_http_returns_503_before_the_first_reading():
    server = serve(b.Tracker(), utc(2026, 12, 15, 23, 0))
    try:
        assert get(server, {"Host": f"127.0.0.1:{b.PORT}"})[0] == 503
    finally:
        server.shutdown()


def test_reset_values_are_kept_per_account():
    t = b.Tracker()
    t.update(utc(2026, 12, 15, 22, 1), {**INFO, "account": "demo", "balance": 100.0, "equity": 100.0})
    t.update(utc(2026, 12, 15, 22, 2), {**INFO, "account": "funded"})
    assert t.payload(utc(2026, 12, 15, 23, 0))["reset_balance"] == 25_000     # funded is the latest
    t.update(utc(2026, 12, 15, 23, 0), {**INFO, "account": "demo", "balance": 100.0, "equity": 100.0})
    assert t.payload(utc(2026, 12, 15, 23, 1))["reset_balance"] == 100


def test_old_snapshot_files_without_an_account_are_ignored(tmp_path):
    store = tmp_path / "s.json"
    store.write_text('{"2026-12-15": {"balance": 1, "equity": 1}}')
    assert b.Tracker(store).snapshots == {}
