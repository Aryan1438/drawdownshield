export type Risk = {
  daily_floor: number; max_floor: number; binding: "daily" | "max";
  buffer: number; breached: boolean; to_target: number | null;
  max_room: number; daily_room: number; shield_room: number | null;
};
export type Consistency = {
  total: number; best_day: number; score_pct: number | null;
  profit_needed: number; passes: boolean;
};
export type GuardResult = {
  decision: "ALLOW" | "WARN" | "BLOCK";
  lots: number;
  budget: number;
  risk_usd: number;
  buffer_after: number;
  binding: string;
  reasons: string[];
  warnings: string[];
};

export type TodayStats = {
  exported: string; trades_today: number; loss_today: number; consecutive_losses: number;
};

export type Market = {
  price: number; atr: number; age_seconds: number; source: string; contract_size: number;
};

export async function get<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

export async function post<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

export const usd = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD" });
