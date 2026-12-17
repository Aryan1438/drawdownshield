from app.guard import check_trade

BASE = dict(initial=25_000, stage="funded", balance=25_000, equity=25_000,
            reset_balance=25_000, reset_equity=25_000, stop_distance=5,
            contract_size=100, trades_today=0, loss_today=0,
            consecutive_losses=0)


def test_clean_allow():
    r = check_trade(**BASE)
    assert r["decision"] == "ALLOW" and r["lots"] > 0


def test_last_trade_warns():
    r = check_trade(**{**BASE, "trades_today": 2})
    assert r["decision"] == "WARN"


def test_floating_loss_counts_toward_daily_limit():
    r = check_trade(**{**BASE, "balance": 25_000, "equity": 24_700})
    assert r["decision"] == "BLOCK"


def test_budget_cut_is_explained():
    r = check_trade(**{**BASE, "loss_today": 250})
    assert r["binding"] == "daily loss left"
    assert any("Risk cut" in w for w in r["warnings"])