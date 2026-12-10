"""50% consistency tracker (2 Step Nano, funded)."""
import csv
import sys


def parse_daily_pnl(text):
    """Daily net P&L from the 'Daily Summary' block of the journal export."""
    rows = list(csv.reader(text.lstrip("\ufeff").splitlines()))
    start = rows.index(["Daily Summary"]) + 2     # skip title and header
    daily = {}
    for row in rows[start:]:
        if not row:
            break
        daily[row[0]] = float(row[4])
    return daily


def read_daily_pnl(path):
    with open(path, encoding="utf-8-sig") as f:
        return parse_daily_pnl(f.read())


def consistency(pnls, limit=0.5):
    pnls = list(pnls)
    total = round(sum(pnls), 2)
    best = max([p for p in pnls if p > 0], default=0)
    required = best / limit
    return {
        "total": total,
        "best_day": best,
        "score_pct": round(best / total * 100, 1) if total > 0 else None,
        "profit_needed": round(max(0, required - total), 2),
        "passes": total > 0 and total >= required,
    }


if __name__ == "__main__":
    print(consistency(read_daily_pnl(sys.argv[1]).values()))
