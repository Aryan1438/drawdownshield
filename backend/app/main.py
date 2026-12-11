from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .consistency import consistency, parse_daily_pnl
from .guard import check_trade
from .risk_engine import Account, TWO_STEP_NANO, position_size

app = FastAPI(title="DrawdownShield API")


class RiskRequest(BaseModel):
    initial: float = Field(25_000, gt=0)
    stage: Literal["phase1", "phase2", "funded"]
    balance: float = Field(gt=0)
    equity: float
    reset_balance: float = Field(gt=0)  # balance at last 5 PM New York
    reset_equity: float = Field(gt=0)   # equity at last 5 PM New York
    stop_distance: float | None = Field(None, gt=0)   # in price units
    contract_size: float = Field(100, gt=0)           # check in MT5


@app.get("/")
def dashboard():
    return FileResponse(Path(__file__).with_name("dashboard.html"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/risk")
def risk(r: RiskRequest):
    account = Account(TWO_STEP_NANO, r.initial)
    account.new_day(r.reset_balance, r.reset_equity)
    result = account.status(r.balance, r.equity,
                            phase=1 if r.stage == "phase2" else 0,
                            funded=r.stage == "funded")
    if r.stop_distance:
        result["lots"] = position_size(result["buffer"], r.stop_distance,
                                       r.contract_size)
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
