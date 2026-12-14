"""Pure pre-trade guard calculations."""
from typing import Literal, TypedDict

from .risk_engine import Account, PLANS, position_size


class GuardResult(TypedDict):
    decision: Literal["ALLOW", "BLOCK"]
    lots: float
    budget: float
    reasons: list[str]


def check_trade(
    initial: float,
    stage: Literal["phase1", "phase2", "funded"],
    balance: float,
    equity: float,
    reset_balance: float,
    reset_equity: float,
    stop_distance: float,
    contract_size: float,
    trades_today: int,
    loss_today: float,
    consecutive_losses: int,
    max_trades: int = 3,
    max_daily_loss: float = 300.0,
    max_consec_losses: int = 2,
    risk_per_trade: float = 100.0,
    plan: Literal["1step", "2step", "2step_nano"] = "2step_nano",
    high_closed: float | None = None,  # highest closed balance, needed for 1step
) -> GuardResult:
    rules = PLANS[plan]
    if rules.trailing and high_closed is None:
        raise ValueError("1 Step needs your highest closed balance.")
    if stage == "phase2" and len(rules.targets) < 2:
        raise ValueError("1 Step has no phase 2.")
    account = Account(rules, initial)
    account.on_balance(max(balance, high_closed or initial))
    account.new_day(reset_balance, reset_equity)
    status = account.status(
        balance,
        equity,
        phase=1 if stage == "phase2" else 0,
        funded=stage == "funded",
    )
    buffer = status["buffer"]
    budget = max(0.0, min(risk_per_trade, max_daily_loss - loss_today, 0.25 * buffer))
    if stage == "funded" and rules.shield is not None:
        open_loss = max(0.0, balance - equity)
        budget = max(0.0, min(budget, rules.shield * initial - open_loss))
    lots = position_size(budget, stop_distance, contract_size, risk_fraction=1)

    reasons = []
    if status["breached"]:
        reasons.append("The account loss limit is breached.")
    if status["shield_hit"]:
        reasons.append("Open floating loss has reached the 2% shield limit.")
    if trades_today >= max_trades:
        reasons.append(f"The daily trade limit of {max_trades} has been reached.")
    if loss_today >= max_daily_loss:
        reasons.append(f"The daily loss limit of ${max_daily_loss:,.2f} has been reached.")
    if consecutive_losses >= max_consec_losses:
        reasons.append(
            f"The consecutive-loss limit of {max_consec_losses} has been reached."
        )
    if lots < 0.01:
        reasons.append("The calculated position is below the 0.01 lot minimum.")

    decision = "BLOCK" if reasons else "ALLOW"
    return {
        "decision": decision,
        "lots": 0.0 if reasons else lots,
        "budget": budget,
        "reasons": reasons,
    }
