import type { Prediction } from "../api";
import { longDate, pct } from "../format";

// Semicircle gauge: 0% at the left end, 100% at the right, with a tick at the threshold.
const CX = 130, CY = 140, R = 104, STROKE = 18;

function point(fraction: number, radius = R): [number, number] {
  const angle = Math.PI * (1 - fraction);
  return [CX + radius * Math.cos(angle), CY - radius * Math.sin(angle)];
}

function arc(to: number): string {
  const [x, y] = point(Math.min(Math.max(to, 0.0001), 1));
  return `M ${CX - R} ${CY} A ${R} ${R} 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}`;
}

function Gauge({ value, threshold }: { value: number; threshold: number }) {
  const [t1x, t1y] = point(threshold, R - STROKE / 2 - 6);
  const [t2x, t2y] = point(threshold, R + STROKE / 2 + 6);
  const [lx, ly] = point(threshold, R + STROKE / 2 + 20);
  return (
    <svg className="gauge" viewBox="0 0 260 172" role="meter"
         aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)}
         aria-label={`${pct(value, 0)} chance of an up day; the strategy buys at ${pct(threshold, 0)}`}>
      <path d={arc(1)} className="gauge-track" strokeWidth={STROKE} />
      <path d={arc(value)} className="gauge-fill" strokeWidth={STROKE} />
      <line x1={t1x} y1={t1y} x2={t2x} y2={t2y} className="gauge-tick" />
      <text x={lx} y={ly} textAnchor={threshold > 0.5 ? "start" : "end"} className="gauge-tick-label">
        Buys at {pct(threshold, 0)}
      </text>
      <text x={CX} y={CY - 26} textAnchor="middle" className="gauge-value">{pct(value, 0)}</text>
      <text x={CX} y={CY - 2} textAnchor="middle" className="gauge-caption">chance of an up day</text>
      <text x={CX - R} y={CY + 26} textAnchor="middle" className="gauge-scale">0%</text>
      <text x={CX + R} y={CY + 26} textAnchor="middle" className="gauge-scale">100%</text>
    </svg>
  );
}

export function Hero({ p }: { p: Prediction }) {
  const long = p.signal === "long";
  return (
    <section className={`card hero ${long ? "is-long" : "is-cash"}`} aria-labelledby="hero-title">
      <div className="hero-text">
        <div className="eyebrow">Signal for the next trading day</div>
        <h2 id="hero-title" className="hero-headline">
          {long ? "Hold the S&P 500" : "Stay in cash"}
        </h2>
        <p className="hero-lede">
          The model gives a <strong>{pct(p.proba_up, 0)}</strong> chance that the S&amp;P 500
          closes higher.{" "}
          {long
            ? `That clears the ${pct(p.threshold, 0)} it needs to buy.`
            : `It only buys at ${pct(p.threshold, 0)} or more, so it sits in Treasury bills.`}
        </p>
        <dl className="hero-facts">
          <div><dt>Based on the close of</dt><dd>{longDate(p.date)}</dd></div>
          <div>
            <dt>S&amp;P 500</dt>
            <dd>{p.close.toLocaleString("en-US", { maximumFractionDigits: 2 })}</dd>
          </div>
          <div><dt>Model trained through</dt><dd>{longDate(p.model_trained_through)}</dd></div>
        </dl>
        {p.data_stale && (
          <div className="notice" role="status">
            <span className="notice-icon" aria-hidden>!</span>
            <span><strong>Data may be out of date.</strong> Fresh market data couldn't be
              downloaded, so this uses the most recent data the server has.</span>
          </div>
        )}
      </div>
      <Gauge value={p.proba_up} threshold={p.threshold} />
    </section>
  );
}
