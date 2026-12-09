import type { Backtest, PerformanceStats } from "../api";
import { number, pct, shortDate } from "../format";

const ROWS: [keyof PerformanceStats, string, (x: number) => string][] = [
  ["total_return", "Total return", (x) => pct(x, 0)],
  ["cagr", "Annual return", (x) => pct(x)],
  ["volatility", "Annual volatility", (x) => pct(x)],
  ["sharpe", "Sharpe ratio", (x) => number(x)],
  ["max_drawdown", "Worst drawdown", (x) => pct(x)],
  ["time_in_market", "Time in market", (x) => pct(x, 0)],
  ["switches_per_year", "Trades per year", (x) => x.toFixed(0)],
];

export function StatsTable({ m }: { m: Backtest["metrics"] }) {
  const [start, end] = m.backtest_period;
  return (
    <section className="card" aria-labelledby="stats-title">
      <h3 id="stats-title">Strategy vs buy and hold</h3>
      <p className="card-note">{shortDate(start)} – {shortDate(end)}, after 0.05% per trade</p>
      <table>
        <thead>
          <tr><th scope="col">Measure</th><th scope="col">Strategy</th><th scope="col">Buy and hold</th></tr>
        </thead>
        <tbody>
          {ROWS.map(([key, label, f]) => (
            <tr key={key}>
              <th scope="row" style={{ fontWeight: 400, color: "var(--text-primary)" }}>{label}</th>
              <td>{f(m.strategy[key])}</td>
              <td>{f(m.buy_and_hold[key])}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
