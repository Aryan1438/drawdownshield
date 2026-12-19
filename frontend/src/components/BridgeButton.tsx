import { RefObject, useState } from "react";
import { fetchBridge, fillFields } from "../bridge";
import { loadReset, saveReset, setAccount } from "../resetStore";

type Props = { formRef: RefObject<HTMLFormElement>; onFilled: () => void };

export default function BridgeButton({ formRef, onFilled }: Props) {
  const [note, setNote] = useState("");

  async function fill() {
    setNote("Reading MT5...");
    try {
      const a = await fetchBridge();
      if (a.stale) {
        setNote("MT5 data is old. Check that MT5 is open and connected.");
        return;
      }
      setAccount(a.account);
      let { reset_balance: rb, reset_equity: re } = a;
      let source = "captured by the bridge at 5 PM New York";
      if (rb === null || re === null) {
        const saved = loadReset(a.account);
        rb = saved ? Number(saved.balance) : null;
        re = saved ? Number(saved.equity) : null;
        source = "saved earlier today";
      }
      const missing = fillFields(formRef.current!, {
        balance: a.balance, equity: a.equity, reset_balance: rb, reset_equity: re,
      });
      if (a.today) fillFields(formRef.current!, { ...a.today });
      if (rb !== null && re !== null) saveReset(String(rb), String(re), a.account);
      onFilled();
      setNote(
        `Filled from your ${a.mode} account on ${a.server}. ` +
        (missing.length
          ? "Enter the balance and equity from the last 5 PM New York yourself. They will be remembered until the next one. "
          : `Daily reset values ${source}. `) +
        (a.today
          ? "Trades, loss and loss streak filled from MT5 history (closed trades plus open positions opened today)."
          : "Today's trades could not be read from MT5. Use the journal CSV or enter them by hand."),
      );
    } catch {
      setNote("Could not reach the MT5 bridge. Start it on this PC, or enter the numbers by hand.");
    }
  }

  return (
    <>
      <button type="button" onClick={fill}>Fill from MT5</button>
      {note && <p role="status">{note}</p>}
    </>
  );
}