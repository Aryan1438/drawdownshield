// The MT5 bridge runs on the trader's own PC. The page reads it directly,
// so account numbers never pass through any server.
export type BridgeToday = {
  trades_today: number;
  loss_today: number;
  consecutive_losses: number;
};

export type BridgeAccount = {
  account: string; server: string; currency: string; mode: string;
  balance: number; equity: number;
  reset_balance: number | null; reset_equity: number | null;
  age_seconds: number; stale: boolean;
  today?: BridgeToday | null;   // missing on an older bridge, null if MT5 history failed
};

const URL = "http://127.0.0.1:8765/account";

export async function fetchBridge(): Promise<BridgeAccount> {
  const res = await fetch(URL, { signal: AbortSignal.timeout(3000) });
  if (!res.ok) throw new Error(`Bridge returned ${res.status}`);
  return res.json();
}

export function fillFields(form: HTMLFormElement, values: Record<string, number | null>) {
  const missing: string[] = [];
  for (const [name, value] of Object.entries(values)) {
    const input = form.elements.namedItem(name) as HTMLInputElement | null;
    if (value === null) {
      missing.push(name);
      if (input) input.value = "";
    } else if (input) input.value = String(value);
  }
  return missing;
}