import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))
import mt5_bridge as b

START = 1_000_000


def deal(pid, entry, t, profit, typ=0, commission=0.0, swap=0.0, fee=0.0):
    return SimpleNamespace(position_id=pid, entry=entry, time=t, profit=profit,
                           commission=commission, swap=swap, fee=fee, type=typ)


def trade(pid, t, profit):
    """One round trip: open deal at t, close deal at t+60."""
    return [deal(pid, 0, t, 0.0), deal(pid, 1, t + 60, profit)]


def test_counts_loss_and_streak():
    deals = trade(1, START + 100, 10) + trade(2, START + 400, -20) + trade(3, START + 700, -30)
    r = b.summarize_deals(deals, START)
    assert r == {"trades_today": 3, "loss_today": 40.0, "consecutive_losses": 2}


def test_win_last_resets_streak():
    deals = trade(1, START + 100, -20) + trade(2, START + 400, -30) + trade(3, START + 700, 5)
    assert b.summarize_deals(deals, START)["consecutive_losses"] == 0


def test_net_profit_gives_zero_loss():
    deals = trade(1, START + 100, 100) + trade(2, START + 400, -20)
    assert b.summarize_deals(deals, START)["loss_today"] == 0.0


def test_ignores_balance_rows_and_open_positions():
    deals = [deal(9, 0, START + 50, 500.0, typ=2)]          # deposit row
    deals += [deal(5, 0, START + 100, 0.0)]                  # opened, not closed
    r = b.summarize_deals(deals, START)
    assert r["trades_today"] == 0


def test_ignores_trades_before_reset():
    deals = trade(1, START - 5000, -100) + trade(2, START + 100, -10)
    r = b.summarize_deals(deals, START)
    assert r["trades_today"] == 1 and r["loss_today"] == 10.0


def test_commission_and_swap_included():
    deals = [deal(1, 0, START + 10, 0.0, commission=-3.0),
             deal(1, 1, START + 70, -10.0, commission=-3.0, swap=-1.0)]
    assert b.summarize_deals(deals, START)["loss_today"] == 17.0


def test_server_offset_shifts_day_boundary():
    inside = trade(1, START + 7200 + 100, -10)    # server t - 2h = START+100 -> today
    outside = trade(2, START + 7200 - 400, -10)   # -> before the reset
    r = b.summarize_deals(inside + outside, START, offset_s=7200)
    assert r["trades_today"] == 1