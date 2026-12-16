// Balance and equity at the daily 5 PM New York reset. Saved only until the
// next reset, and only for the account they came from, so a stale or
// other-account value can't give a wrong verdict.
const KEY = "drawdownshield.reset";

export type Reset = { day: string; balance: string; equity: string; account: string | null };

let lastAccount: string | null = null;
export const setAccount = (account: string | null) => { lastAccount = account; };

/** The trading day starts at 5 PM New York. Returns its date label. */
export function resetDay(now = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", hourCycle: "h23",
  }).formatToParts(now);
  const n = (type: string) => Number(parts.find((p) => p.type === type)?.value);
  const wallClock = Date.UTC(n("year"), n("month") - 1, n("day"), n("hour"));
  return new Date(wallClock - 17 * 3600 * 1000).toISOString().slice(0, 10);
}

export function loadReset(account: string | null = null): Reset | null {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? "null");
    if (!v || typeof v.balance !== "string" || typeof v.equity !== "string") return null;
    if (v.day !== resetDay()) return null;
    if (account && v.account && account !== v.account) return null;
    return v;
  } catch {
    return null;
  }
}

export function saveReset(balance: string, equity: string, account: string | null = lastAccount) {
  if (!(Number(balance) > 0) || !(Number(equity) > 0)) return;
  try {
    localStorage.setItem(KEY, JSON.stringify({ day: resetDay(), balance, equity, account }));
  } catch {
    // Storage can be blocked. The form still works without it.
  }
}

export function rememberReset(data: FormData) {
  const balance = data.get("reset_balance");
  const equity = data.get("reset_equity");
  if (typeof balance === "string" && typeof equity === "string") saveReset(balance, equity);
}
