import type { Backtest } from "../api";
import { pct } from "../format";

export function KeyNumbers({ m }: { m: Backtest["metrics"] }) {
  const { prediction: p, strategy: s, buy_and_hold: b } = m;
  const items = [
    {
      label: "Right when it says “up”",
      value: pct(p.precision),
      compare: `vs ${pct(p.base_rate)} if you always guessed “up”`,
    },
    { label: "Worst drop", value: pct(s.max_drawdown, 0), compare: `vs ${pct(b.max_drawdown, 0)} just holding the index` },
    { label: "Yearly return", value: pct(s.cagr), compare: `vs ${pct(b.cagr)} just holding the index` },
  ];
  return (
    <div className="key-numbers">
      {items.map((t) => (
        <div className="card key-number" key={t.label}>
          <div className="key-label">{t.label}</div>
          <div className="key-value">{t.value}</div>
          <div className="key-compare">{t.compare}</div>
        </div>
      ))}
    </div>
  );
}

/** One plain-English sentence summarizing the backtest, built from the numbers. */
export function bottomLine(m: Backtest["metrics"]): string {
  const { prediction: p, strategy: s, buy_and_hold: b } = m;
  const calls = p.edge > 0 ? "Its “up” calls beat the odds" : "Its “up” calls don't beat the odds";
  const safer = s.max_drawdown > b.max_drawdown ? " and it avoided the worst drops" : "";
  const earned = s.cagr >= b.cagr
    ? "and it also earned more than holding the index after trading costs."
    : "but simply holding the index still earned more after trading costs.";
  return `${calls}${safer}, ${earned}`;
}
