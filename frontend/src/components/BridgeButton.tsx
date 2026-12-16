import { RefObject, useState } from "react";
import { fetchBridge, fillFields } from "../bridge";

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
      const missing = fillFields(formRef.current!, {
        balance: a.balance,
        equity: a.equity,
        reset_balance: a.reset_balance,
        reset_equity: a.reset_equity,
      });
      onFilled();
      setNote(
        `Filled from your ${a.mode} account on ${a.server}. ` +
        (missing.length ? "Enter the 5 PM New York values yourself: the bridge was not running then." : ""),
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
