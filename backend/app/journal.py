"""Today's discipline numbers from the Blue Guardian journal export.
"Today" is the export date, grouped by the journal's own Date column.
Only closed trades appear in the export."""
import csv
from datetime import datetime


def today_stats(text):
    rows = list(csv.reader(text.lstrip("\ufeff").splitlines()))
    exported = next((r[1] for r in rows if r and r[0] == "Export Date"), None)
    if exported is None:
        raise ValueError("Export Date is missing")
    start = rows.index(["All Trades"]) + 1
    header = rows[start]
    trades = []
    for row in rows[start + 1:]:
        if not row:
            break
        trades.append(dict(zip(header, row, strict=True)))

    day = exported[:10]
    today = sorted(
        (t for t in trades if t["Date"] == day),
        key=lambda t: datetime.strptime(t["Close Time"], "%d-%m-%Y, %H:%M:%S"),
    )
    pnls = [float(t["Net P&L"]) for t in today]

    streak = 0
    for pnl in reversed(pnls):
        if pnl >= 0:
            break
        streak += 1

    return {
        "exported": exported,
        "trades_today": len(pnls),
        "loss_today": round(max(0.0, -sum(pnls)), 2),
        "consecutive_losses": streak,
    }
