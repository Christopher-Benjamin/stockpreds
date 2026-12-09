import { useEffect, useMemo, useRef, useState } from "react";
import type { KeyboardEvent, PointerEvent, RefObject } from "react";
import type { Backtest } from "../api";
import { dollars, shortDate } from "../format";

type Point = Backtest["equity_curve"][number];

const SERIES = [
  { key: "strategy", name: "Strategy", color: "var(--series-1)" },
  { key: "buy_hold", name: "Buy and hold", color: "var(--series-2)" },
] as const;

const HEIGHT = 300;
// Right margin holds the end labels; on narrow screens they are dropped
// (the legend still names each line) so the plot can use the full width.
const NARROW = 480;
const marginsFor = (width: number) =>
  ({ top: 12, right: width < NARROW ? 12 : 132, bottom: 28, left: 44 });

function useWidth(ref: RefObject<HTMLElement | null>) {
  const [width, setWidth] = useState(0);
  useEffect(() => {
    if (!ref.current) return;
    const obs = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    obs.observe(ref.current);
    return () => obs.disconnect();
  }, [ref]);
  return width;
}

function yTicks(max: number): number[] {
  const step = max <= 2 ? 0.5 : max <= 6 ? 1 : 2;
  const top = Math.ceil(max / step) * step;
  return Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
}

function nearestIndex(times: number[], t: number): number {
  let lo = 0, hi = times.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (times[mid] < t) lo = mid; else hi = mid;
  }
  return t - times[lo] < times[hi] - t ? lo : hi;
}

export function EquityChart({ points }: { points: Point[] }) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const width = useWidth(wrapRef);
  const [active, setActive] = useState<number | null>(null);

  const times = useMemo(() => points.map((p) => Date.parse(p.date)), [points]);
  const ticks = useMemo(
    () => yTicks(Math.max(...points.map((p) => Math.max(p.strategy, p.buy_hold)))),
    [points],
  );

  const M = marginsFor(width);
  const innerW = Math.max(width - M.left - M.right, 10);
  const innerH = HEIGHT - M.top - M.bottom;
  const t0 = times[0], t1 = times[times.length - 1];
  const yTop = ticks[ticks.length - 1];
  const x = (t: number) => M.left + ((t - t0) / (t1 - t0)) * innerW;
  const y = (v: number) => M.top + innerH - (v / yTop) * innerH;

  const paths = SERIES.map((s) =>
    points.map((p, i) => `${i ? "L" : "M"}${x(times[i]).toFixed(1)},${y(p[s.key]).toFixed(1)}`).join(""),
  );

  const firstYear = new Date(t0).getFullYear() + 1;
  const lastYear = new Date(t1).getFullYear();
  const yearStep = innerW < 520 ? 4 : 2;
  const years: number[] = [];
  for (let yr = firstYear; yr <= lastYear; yr += yearStep) years.push(yr);

  const last = points[points.length - 1];
  const endYs = SERIES.map((s) => y(last[s.key]));
  const showEndLabels = width >= NARROW && Math.abs(endYs[0] - endYs[1]) >= 16;

  function onPointerMove(e: PointerEvent<SVGRectElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const t = t0 + ((e.clientX - rect.left) / rect.width) * (t1 - t0);
    setActive(nearestIndex(times, t));
  }

  function onKeyDown(e: KeyboardEvent<SVGRectElement>) {
    const lastIdx = points.length - 1;
    const cur = active ?? lastIdx;
    const next = { ArrowLeft: cur - 1, ArrowRight: cur + 1, Home: 0, End: lastIdx }[e.key];
    if (next !== undefined) {
      e.preventDefault();
      setActive(Math.min(Math.max(next, 0), lastIdx));
    } else if (e.key === "Escape") {
      setActive(null);
    }
  }

  const a = active === null ? null : points[active];
  const ax = active === null ? 0 : x(times[active]);
  const tooltipLeft = ax + 196 > width ? ax - 188 : ax + 12;

  return (
    <section className="card chart-card" aria-labelledby="equity-title">
      <div className="card-header">
        <div>
          <h3 id="equity-title">Growth of $1</h3>
          <p className="card-note">Includes dividends, T-bill interest and 0.05% per trade</p>
        </div>
        <div className="legend">
          {SERIES.map((s) => (
            <span className="legend-item" key={s.key}>
              <span className="line-key" style={{ background: s.color }} />
              {s.name}
            </span>
          ))}
        </div>
      </div>

      <div className="chart" ref={wrapRef}>
        {width > 0 && (
          <svg width={width} height={HEIGHT} role="img"
               aria-label={`Line chart. $1 grew to ${dollars(last.strategy)} with the strategy and ${dollars(last.buy_hold)} with buy and hold.`}>
            {ticks.map((v) => (
              <g key={v}>
                <line x1={M.left} x2={M.left + innerW} y1={y(v)} y2={y(v)}
                      stroke={v === 0 ? "var(--axis)" : "var(--grid)"} strokeWidth={1} />
                <text x={M.left - 8} y={y(v)} dy="0.32em" textAnchor="end">${v}</text>
              </g>
            ))}
            {years.map((yr) => (
              <text key={yr} x={x(Date.UTC(yr, 0, 1))} y={HEIGHT - 8} textAnchor="middle">{yr}</text>
            ))}

            {SERIES.map((s, i) => (
              <path key={s.key} d={paths[i]} fill="none" stroke={s.color} strokeWidth={2}
                    strokeLinejoin="round" strokeLinecap="round" />
            ))}

            {SERIES.map((s, i) => (
              <g key={s.key}>
                <circle cx={x(t1)} cy={endYs[i]} r={4} fill={s.color}
                        stroke="var(--surface)" strokeWidth={2} />
                {showEndLabels && (
                  <text className="end-label" x={x(t1) + 10} y={endYs[i]} dy="0.32em">
                    {s.name} {dollars(last[s.key])}
                  </text>
                )}
              </g>
            ))}

            {a && (
              <g pointerEvents="none">
                <line x1={ax} x2={ax} y1={M.top} y2={M.top + innerH} stroke="var(--axis)" strokeWidth={1} />
                {SERIES.map((s) => (
                  <circle key={s.key} cx={ax} cy={y(a[s.key])} r={4} fill={s.color}
                          stroke="var(--surface)" strokeWidth={2} />
                ))}
              </g>
            )}

            <rect className="overlay" x={M.left} y={M.top} width={innerW} height={innerH}
                  fill="transparent" tabIndex={0}
                  aria-label="Chart values. Use the left and right arrow keys to move through dates."
                  onPointerMove={onPointerMove} onPointerLeave={() => setActive(null)}
                  onKeyDown={onKeyDown} onBlur={() => setActive(null)} />
          </svg>
        )}

        {a && (
          <div className="tooltip" style={{ left: tooltipLeft, top: M.top }} aria-live="polite">
            <div className="date">{shortDate(a.date)}</div>
            {SERIES.map((s) => (
              <div className="row" key={s.key}>
                <span className="line-key" style={{ background: s.color }} />
                <strong>{dollars(a[s.key])}</strong>
                <span className="muted">{s.name}</span>
              </div>
            ))}
          </div>
        )}
      </div>

    </section>
  );
}

/** Table view of the chart: value at the end of each year, plus the final day. */
export function EquityTable({ points }: { points: Point[] }) {
  const yearly = points.filter(
    (p, i) => i === points.length - 1 || p.date.slice(0, 4) !== points[i + 1].date.slice(0, 4),
  );
  return (
    <table>
      <caption className="sr-only">Growth of $1 at the end of each year</caption>
      <thead>
        <tr><th scope="col">Date</th><th scope="col">Strategy</th><th scope="col">Buy and hold</th></tr>
      </thead>
      <tbody>
        {yearly.map((p) => (
          <tr key={p.date}>
            <td>{shortDate(p.date)}</td>
            <td>{dollars(p.strategy)}</td>
            <td>{dollars(p.buy_hold)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
