"""Pure pre-trade guard calculations."""
from typing import Literal, TypedDict

from .risk_engine import Account, PLANS, position_size


class GuardResult(TypedDict):
    decision: Literal["ALLOW", "WARN", "BLOCK"]
    lots: float
    budget: float
    risk_usd: float       # real loss if the stop hits, after lot rounding
    buffer_after: float   # buffer left if the stop hits
    binding: str          # which limit set the budget
    reasons: list[str]    # why BLOCK
    warnings: list[str]   # why WARN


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
    open_loss = max(0.0, balance - equity)
    day_loss = loss_today + open_loss  # closed + floating

    # Budget = smallest of every cap. Track which one binds.
    caps = {
        "risk per trade": risk_per_trade,
        "daily loss left": max_daily_loss - day_loss,
        "25% of buffer": 0.25 * buffer,
    }
    if stage == "funded" and rules.shield is not None:
        caps["funded shield"] = rules.shield * initial - open_loss
    binding = min(caps, key=caps.get)
    budget = max(0.0, caps[binding])
    lots = position_size(budget, stop_distance, contract_size, risk_fraction=1)
    risk_usd = round(lots * stop_distance * contract_size, 2)
    buffer_after = round(buffer - risk_usd, 2)

    reasons = []
    if status["breached"]:
        reasons.append("The account loss limit is breached.")
    if status["shield_hit"]:
        reasons.append("Open floating loss has reached the 2% shield limit.")
    if trades_today >= max_trades:
        reasons.append(f"The daily trade limit of {max_trades} has been reached.")
    if day_loss >= max_daily_loss:
        reasons.append(
            f"The daily loss limit of ${max_daily_loss:,.2f} has been reached "
            f"(closed ${loss_today:,.2f} + floating ${open_loss:,.2f})."
        )
    if consecutive_losses >= max_consec_losses:
        reasons.append(
            f"The consecutive-loss limit of {max_consec_losses} has been reached."
        )
    if lots < 0.01:
        reasons.append("The calculated position is below the 0.01 lot minimum.")

    warnings = []
    if not reasons:
        if binding != "risk per trade":
            warnings.append(
                f"Risk cut to ${budget:,.2f} (limit: {binding}), "
                f"below your ${risk_per_trade:,.2f} per trade."
            )
        if trades_today == max_trades - 1:
            warnings.append("This is your last allowed trade today.")
        if consecutive_losses == max_consec_losses - 1:
            warnings.append("One more loss hits your consecutive-loss limit.")
        if day_loss >= 0.7 * max_daily_loss:
            warnings.append(
                f"{day_loss / max_daily_loss:.0%} of your daily loss limit is used."
            )
        if buffer_after < 2 * risk_per_trade:
            warnings.append(
                f"If this stops out, only ${buffer_after:,.2f} of buffer is left."
            )

    decision = "BLOCK" if reasons else "WARN" if warnings else "ALLOW"
    return {
        "decision": decision,
        "lots": 0.0 if reasons else lots,
        "budget": round(budget, 2),
        "risk_usd": 0.0 if reasons else risk_usd,
        "buffer_after": buffer_after,
        "binding": binding,
        "reasons": reasons,
        "warnings": warnings,
    }