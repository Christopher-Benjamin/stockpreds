// Uses a true minus sign (−) for negatives, as in print.
export const pct = (x: number, digits = 1) =>
  `${x < 0 ? "−" : ""}${Math.abs(x * 100).toFixed(digits)}%`;

export const signedPts = (x: number, digits = 1) =>
  `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(digits)} pts`;

export const dollars = (x: number) => `$${x.toFixed(2)}`;

export const number = (x: number, digits = 2) => x.toFixed(digits);

export const longDate = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-US", {
    weekday: "short", month: "short", day: "numeric", year: "numeric",
  });

export const monthYear = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });

export const shortDate = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric",
  });

// Plain-English names for the model's feature columns (src/features.py).
const FEATURE_NAMES: Record<string, string> = {
  ret_1: "1-day return", ret_5: "5-day return", ret_20: "20-day return",
  range_pct: "Day's high–low range", gap: "Opening gap", close_pos: "Close position in day's range",
  vol_ratio_20: "Volume vs 20-day avg",
  rv_10: "10-day volatility", rv_20: "20-day volatility", rv_60: "60-day volatility",
  rv_ratio: "Short vs long volatility",
  rsi_14: "RSI (14-day)", drawdown_252: "Distance from 1-year high",
  vix: "VIX level", vix_chg_1: "VIX 1-day change", vix_chg_5: "VIX 5-day change",
  vix_z_252: "VIX vs 1-year average", vix_stlt: "VIX short vs long term",
  vix_vol_21: "VIX volatility", vix_minus_rv: "VIX minus realized volatility",
  tnx_chg_5: "10-yr yield 5-day change", tnx_chg_20: "10-yr yield 20-day change",
  term_spread: "10-yr minus 3-month yield", dow: "Day of week", month: "Month",
};

export function featureName(key: string): string {
  if (FEATURE_NAMES[key]) return FEATURE_NAMES[key];
  const ratio = key.match(/^close_ratio_(\d+)$/);
  if (ratio) return `Close vs ${ratio[1]}-day average`;
  const trend = key.match(/^trend_(\d+)$/);
  if (trend) return `Share of up days, ${trend[1]}-day`;
  return key;
}
