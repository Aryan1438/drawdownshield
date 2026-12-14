import pytest

from app.journal import today_stats

HEADER = '"Date","Close Time","Net P&L"\n'


def export(*trades, day="2026-01-05"):
    rows = "".join(f'"{d}","{t}","{p}"\n' for d, t, p in trades)
    return f'\ufeff"Export Date","{day} 18:00:00"\n\n"All Trades"\n{HEADER}{rows}'


def test_counts_only_the_export_day_in_close_order():
    r = today_stats(export(
        ("2026-01-04", "04-01-2026, 10:00:00", -500),
        ("2026-01-05", "05-01-2026, 12:00:00", -30),
        ("2026-01-05", "05-01-2026, 09:00:00", 100),
        ("2026-01-05", "05-01-2026, 13:00:00", -90),
    ))
    assert r["trades_today"] == 3
    assert r["loss_today"] == 20
    assert r["consecutive_losses"] == 2


def test_profitable_day_has_no_loss():
    r = today_stats(export(("2026-01-05", "05-01-2026, 09:00:00", 50)))
    assert r["loss_today"] == 0 and r["consecutive_losses"] == 0


def test_no_trades_on_export_day():
    r = today_stats(export())
    assert r["trades_today"] == 0 and r["loss_today"] == 0


def test_rejects_other_files():
    with pytest.raises(ValueError):
        today_stats("a,b\n1,2\n")
