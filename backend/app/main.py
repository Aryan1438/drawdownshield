from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .consistency import consistency, parse_daily_pnl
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
    return consistency(daily.values())
