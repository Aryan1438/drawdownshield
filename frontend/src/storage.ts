export const SETTINGS = "drawdownshield.settings";
export const PLANS = ["2step_nano", "2step", "1step"];

export type Saved = Record<string, string>;

export function loadSaved(key: string): Saved {
  try {
    const value = JSON.parse(localStorage.getItem(key) ?? "{}");
    if (typeof value !== "object" || value === null) return {};
    return Object.fromEntries(
      Object.entries(value).filter(([, v]) => typeof v === "string"),
    ) as Saved;
  } catch {
    return {};
  }
}

export function save(key: string, values: Saved) {
  try {
    localStorage.setItem(key, JSON.stringify({ ...loadSaved(key), ...values }));
  } catch {
    // Storage can be blocked. The form still works without it.
  }
}
