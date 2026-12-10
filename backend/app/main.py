from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .risk_engine import Account, TWO_STEP_NANO, position_size

app = FastAPI(title="DrawdownShield API")


class RiskRequest(BaseModel):
    initial: float = Field(25_000, gt=0)
    stage: Literal["phase1", "phase2", "funded"]
    balance: float
    equity: float
    reset_balance: float      # balance at last 5 PM New York
    reset_equity: float       # equity at last 5 PM New York
    stop_distance: float | None = Field(None, gt=0)   # in price units
    contract_size: float = Field(100, gt=0)           # check in MT5


@app.get("/health")
def health():
    return {"status": "ok"}
    balance: float = Field(gt=0)
    equity: float
    reset_balance: float = Field(gt=0)   # balance at last 5 PM New York
    reset_equity: float = Field(gt=0)    # equity at last 5 PM New York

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