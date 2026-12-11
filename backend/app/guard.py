"""Pure pre-trade guard calculations."""
from typing import Literal, TypedDict

from .risk_engine import Account, TWO_STEP_NANO, position_size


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
) -> GuardResult:
    account = Account(TWO_STEP_NANO, initial)
    account.new_day(reset_balance, reset_equity)
    status = account.status(
        balance,
        equity,
        phase=1 if stage == "phase2" else 0,
        funded=stage == "funded",
    )
    buffer = status["buffer"]
    budget = max(0.0, min(risk_per_trade, max_daily_loss - loss_today, 0.25 * buffer))
    lots = position_size(budget, stop_distance, contract_size, risk_fraction=1)

    reasons = []
    if status["breached"]:
        reasons.append("The account loss limit is breached.")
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
