"""Blue Guardian CFD risk engine (1 Step / 2 Step Standard, 2 Step Nano).
Rules taken from Blue Guardian's help centre, checked 10 Dec 2026."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Rules:
    name: str
    targets: tuple          # profit target per phase
    daily_loss: float       # fraction of initial balance
    max_dd: float           # fraction of initial balance
    trailing: bool
    min_profit_days: int = 3
    profit_day: float = 0.005
    shield: float | None = 0.02  # funded only: floating loss that closes trades


ONE_STEP = Rules("1 Step Standard", (0.09,), 0.04, 0.06, True)
TWO_STEP = Rules("2 Step Standard", (0.08, 0.04), 0.04, 0.08, False)
TWO_STEP_NANO = Rules("2 Step Nano", (0.08, 0.05), 0.03, 0.10, False,
                      min_profit_days=0, shield=None)

PLANS = {"1step": ONE_STEP, "2step": TWO_STEP, "2step_nano": TWO_STEP_NANO}


class Account:
    def __init__(self, rules: Rules, initial: float):
        self.rules, self.initial = rules, initial
        self.high_closed = initial      # highest closed balance
        self.day_ref = initial          # max(balance, equity) at reset

    def on_balance(self, balance: float):
        """Call after every closed trade."""
        self.high_closed = max(self.high_closed, balance)

    def new_day(self, balance: float, equity: float):
        """Call at 5:00 PM New York time."""
        self.day_ref = max(balance, equity)

    @property
    def daily_floor(self):
        return self.day_ref - self.rules.daily_loss * self.initial

    @property
    def max_floor(self):
        gap = self.rules.max_dd * self.initial
        if not self.rules.trailing:
            return self.initial - gap
        return min(self.initial, self.high_closed - gap)

    def status(self, balance: float, equity: float, phase=0, funded=False):
        floor = max(self.daily_floor, self.max_floor)
        buffer = equity - floor
        target = None if funded else self.initial * (1 + self.rules.targets[phase])
        shield_room = None
        if funded and self.rules.shield is not None:
            open_loss = max(0.0, balance - equity)
            shield_room = max(0.0, self.rules.shield * self.initial - open_loss)
        return {
            "daily_floor": round(self.daily_floor, 2),
            "max_floor": round(self.max_floor, 2),
            "binding": "daily" if self.daily_floor >= self.max_floor else "max",
            "buffer": round(buffer, 2),
            "max_room": round(equity - self.max_floor, 2),
            "daily_room": round(equity - self.daily_floor, 2),
            "shield_room": None if shield_room is None else round(shield_room, 2),
            "breached": buffer <= 0,    # touching the floor counts (conservative)
            "to_target": None if target is None else round(max(0, target - balance), 2),
            "shield_hit": funded and self.rules.shield is not None
                          and balance - equity >= self.rules.shield * self.initial,
        }


def position_size(buffer, stop_distance, contract_size, risk_fraction=0.25,
                  lot_step=0.01):
    """Lots such that a stop-out loses at most risk_fraction of the buffer.
    Ignores spread, commission, slippage and other open positions."""
    if stop_distance <= 0 or contract_size <= 0:
        raise ValueError("stop_distance and contract_size must be positive")
    raw = max(0, buffer) * risk_fraction / (stop_distance * contract_size)
    return round(math.floor(raw / lot_step + 1e-9) * lot_step, 8)
