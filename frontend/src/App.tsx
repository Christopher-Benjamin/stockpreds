import { useEffect, useState } from "react";
import { api } from "./api";
import type { Backtest, ModelInfo, Prediction } from "./api";
import { EquityChart, EquityTable } from "./components/EquityChart";
import { FeatureChart } from "./components/FeatureChart";
import { Hero } from "./components/Hero";
import { KeyNumbers, bottomLine } from "./components/KeyNumbers";
import { StatsTable } from "./components/StatsTable";
import { monthYear, pct } from "./format";

interface Data {
  prediction: Prediction;
  model: ModelInfo;
  backtest: Backtest;
}

export default function App() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.prediction(), api.model(10), api.backtest("W")])
      .then(([prediction, model, backtest]) => setData({ prediction, model, backtest }))
      .catch((e: Error) => setError(e.message));
  }, []);

  return (
    <div className="page">
      <header className="top">
        <h1>S&amp;P 500 Direction Predictor</h1>
        <span className="tag">Educational project · Not financial advice</span>
      </header>

      {error && (
        <div className="card status" role="alert">
          <p><strong>Couldn't reach the API.</strong> {error}</p>
          <p className="muted">Start it from the project folder with{" "}
            <code>.venv/bin/uvicorn backend.main:app</code>, then reload this page.</p>
        </div>
      )}
      {!data && !error && <div className="status muted">Loading the latest market data…</div>}
      {data && <Dashboard {...data} />}

      <footer>
        Market data from Yahoo Finance. Built by Christopher Benjamin.
      </footer>
    </div>
  );
}

function Dashboard({ prediction, model, backtest }: Data) {
  const m = backtest.metrics;
  const [start, end] = m.backtest_period;
  return (
    <main>
      <Hero p={prediction} />

      <section className="section" aria-labelledby="results-title">
        <h2 id="results-title">How has it done?</h2>
        <p className="section-note">
          Tested on {monthYear(start)} – {monthYear(end)}, data the model never trained on.
        </p>
        <KeyNumbers m={m} />
        <EquityChart points={backtest.equity_curve} />
        <p className="bottom-line"><strong>Bottom line:</strong> {bottomLine(m)}</p>
      </section>

      <details className="more">
        <summary>More details: full statistics, what the model looks at, and how it was tested</summary>
        <div className="more-grid">
          <StatsTable m={m} />
          <FeatureChart model={model} />
        </div>
        <section className="card prose" aria-labelledby="method-title">
          <h3 id="method-title">How it was tested</h3>
          <ul>
            <li>
              A random forest is retrained every 250 trading days on earlier data only, then
              predicts the following days. No result shown here comes from data it trained on.
            </li>
            <li>
              The {pct(prediction.threshold, 0)} buying threshold was chosen on 2002–2013, before the
              period shown.
            </li>
            <li>
              The strategy holds SPY (with dividends) when the model says “up” and Treasury bills
              otherwise. It is in the market {pct(m.strategy.time_in_market, 0)} of the time and
              trades about {m.strategy.switches_per_year.toFixed(0)} times a year, at 0.05% per trade.
            </li>
            <li>
              The edge is small and only borderline statistically. Much of it comes from buying right
              after sharp sell-offs, so a few rebound days (March 2020, April 2025) account for much
              of the strategy's gain.
            </li>
          </ul>
        </section>
        <section className="card" aria-labelledby="yearly-title">
          <h3 id="yearly-title">Growth of $1, year by year</h3>
          <EquityTable points={backtest.equity_curve} />
        </section>
      </details>
    </main>
  );
}
