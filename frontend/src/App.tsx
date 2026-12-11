import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard";
import TradeGuard from "./pages/TradeGuard";
import Home from "./pages/Home";

const pages = { home: "Home", dashboard: "Dashboard", guard: "Pre-trade guard" } as const;
type Page = keyof typeof pages;
const current = (): Page => {
  const h = location.hash.slice(1);
  return h in pages ? (h as Page) : "home";
};

export default function App() {
  const [page, setPage] = useState<Page>(current);
  useEffect(() => {
    const on = () => setPage(current());
    addEventListener("hashchange", on);
    return () => removeEventListener("hashchange", on);
  }, []);
  return (
    <>
      <nav>
        <b>DrawdownShield</b>
        {Object.entries(pages).map(([k, v]) => (
          <a key={k} href={`#${k}`} className={page === k ? "on" : ""}>{v}</a>
        ))}
      </nav>
      <main>{page === "home" ? <Home /> : page === "guard" ? <TradeGuard /> : <Dashboard />}</main>
    </>
  );
}
