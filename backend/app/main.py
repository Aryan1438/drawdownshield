from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator

from .consistency import consistency, parse_daily_pnl
from .guard import check_trade
from .journal import today_stats
from .market import INTERVALS, SYMBOLS, snapshot
from .risk_engine import Account, PLANS

app = FastAPI(title="DrawdownShield API")


class RiskRequest(BaseModel):
    plan: Literal["1step", "2step", "2step_nano"] = "2step_nano"
    high_closed: float | None = Field(None, gt=0)
    initial: float = Field(25_000, gt=0)
    stage: Literal["phase1", "phase2", "funded"]
    balance: float = Field(gt=0)
    equity: float
    reset_balance: float = Field(gt=0)  # balance at last 5 PM New York
    reset_equity: float = Field(gt=0)   # equity at last 5 PM New York
    stop_distance: float | None = Field(None, gt=0)   # in price units
    contract_size: float = Field(100, gt=0)           # check in MT5

    @model_validator(mode="after")
    def plan_inputs(self):
        if self.plan == "1step" and self.high_closed is None:
            raise ValueError("1 Step needs your highest closed balance.")
        if self.plan == "1step" and self.stage == "phase2":
            raise ValueError("1 Step has no phase 2.")
        return self


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).with_name("dashboard.html"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/risk")
def risk(r: RiskRequest):
    account = Account(PLANS[r.plan], r.initial)
    account.on_balance(max(r.balance, r.high_closed or r.initial))
    account.new_day(r.reset_balance, r.reset_equity)
    result = account.status(r.balance, r.equity,
                            phase=1 if r.stage == "phase2" else 0,
                            funded=r.stage == "funded")
    return result


class Journal(BaseModel):
    csv: str = Field(max_length=1_000_000)


@app.post("/consistency")
def check_consistency(j: Journal):
    try:
        daily = parse_daily_pnl(j.csv)
    except (ValueError, IndexError):
        raise HTTPException(422, "Not a journal export")
    return {**consistency(daily.values()), "daily": daily}


@app.post("/journal/today")
def journal_today(j: Journal):
    try:
        return today_stats(j.csv)
    except (ValueError, IndexError, KeyError):
        raise HTTPException(422, "Not a journal export")


@app.get("/market/{symbol}")
def market(symbol: str, interval: str = "5m"):
    if symbol not in SYMBOLS or interval not in INTERVALS:
        raise HTTPException(404, "Unknown symbol or interval")
    try:
        return snapshot(symbol, interval)
    except (OSError, ValueError):
        raise HTTPException(502, "Market data is unavailable")


class GuardRequest(RiskRequest):
    stop_distance: float = Field(gt=0)
    trades_today: int = Field(ge=0)
    loss_today: float = Field(ge=0)
    consecutive_losses: int = Field(ge=0)
    max_trades: int = Field(default=3, gt=0)
    max_daily_loss: float = Field(default=300, gt=0)
    max_consec_losses: int = Field(default=2, gt=0)
    risk_per_trade: float = Field(default=100, gt=0)


@app.post("/guard")
def guard(r: GuardRequest):
    return check_trade(**r.model_dump())
