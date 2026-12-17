import pytest

from app.guard import check_trade
from app.main import RiskRequest, risk

BASE = {
    "initial": 25_000,
    "stage": "funded",
    "balance": 25_000,
    "equity": 25_000,
    "reset_balance": 25_000,
    "reset_equity": 25_000,
    "stop_distance": 5,
    "contract_size": 100,
    "trades_today": 0,
    "loss_today": 0,
    "consecutive_losses": 0,
}


def test_allows_trade_with_default_budget():
    result = check_trade(**BASE)
    assert result["decision"] == "ALLOW"
    assert result["lots"] == 0.2
    assert result["budget"] == 100
    assert result["risk_usd"] == 100
    assert result["reasons"] == []
    assert result["warnings"] == []


def test_daily_loss_reduces_trade_budget():
    result = check_trade(**{**BASE, "loss_today": 250})
    assert result["decision"] == "WARN"
    assert result["lots"] == 0.1
    assert result["budget"] == 50


def test_daily_loss_above_limit_clamps_budget_to_zero():
    result = check_trade(**{**BASE, "loss_today": 350})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert result["budget"] == 0


def test_blocks_when_account_limit_is_breached():
    result = check_trade(**{**BASE, "equity": 24_250})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert "account loss limit" in " ".join(result["reasons"]).lower()


def test_blocks_at_maximum_trades():
    result = check_trade(**{**BASE, "trades_today": 3})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert "daily trade limit" in " ".join(result["reasons"]).lower()


def test_blocks_at_maximum_daily_loss():
    result = check_trade(**{**BASE, "loss_today": 300})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert "daily loss limit" in " ".join(result["reasons"]).lower()


def test_blocks_at_maximum_consecutive_losses():
    result = check_trade(**{**BASE, "consecutive_losses": 2})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert "consecutive-loss limit" in " ".join(result["reasons"]).lower()


def test_blocks_when_position_is_below_minimum_lot():
    result = check_trade(**{**BASE, "stop_distance": 1_001})
    assert result["decision"] == "BLOCK"
    assert result["lots"] == 0
    assert "0.01 lot minimum" in " ".join(result["reasons"])


def test_risk_response_does_not_include_lot_size():
    request = RiskRequest(
        stage="funded",
        balance=25_000,
        equity=25_000,
        reset_balance=25_000,
        reset_equity=25_000,
        stop_distance=5,
    )
    assert "lots" not in risk(request)


def test_two_step_standard_has_tighter_max_floor_than_nano():
    values = {**BASE, "balance": 23_100, "equity": 23_100,
              "reset_balance": 23_100, "reset_equity": 23_100}
    assert check_trade(**values)["decision"] == "ALLOW"  # Nano floor 22,500
    standard = check_trade(**{**values, "plan": "2step", "stop_distance": 1})
    assert standard["budget"] == 25  # floor 23,000, a quarter of 100


def test_one_step_floor_trails_highest_closed_balance():
    result = check_trade(**{**BASE, "plan": "1step", "high_closed": 26_000,
                            "balance": 24_600, "equity": 24_600,
                            "reset_balance": 24_600, "reset_equity": 24_600})
    assert result["budget"] == 25  # floor 24,500


def test_one_step_requires_highest_closed_balance():
    with pytest.raises(ValueError):
        check_trade(**{**BASE, "plan": "1step"})


def test_standard_funded_blocks_at_shield_limit():
    result = check_trade(**{**BASE, "plan": "2step", "equity": 24_500})
    assert result["decision"] == "BLOCK"
    assert "shield" in " ".join(result["reasons"])
