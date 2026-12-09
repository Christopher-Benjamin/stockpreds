// Typed client for the FastAPI backend (see backend/main.py).
// In development Vite proxies /api to localhost:8000; for a deployed build,
// set VITE_API_URL to the API's address.

const BASE = import.meta.env.VITE_API_URL ?? "";

export interface Prediction {
  date: string;
  close: number;
  proba_up: number;
  threshold: number;
  signal: "long" | "cash";
  horizon_days: number;
  data_stale: boolean;
  model_trained_through: string;
  disclaimer: string;
}

export interface ModelInfo {
  model_type: string;
  threshold: number;
  horizon_days: number;
  trained_through: string;
  sklearn_version: string;
  feature_importances: { feature: string; importance: number }[];
}

export interface PerformanceStats {
  total_return: number;
  cagr: number;
  volatility: number;
  sharpe: number;
  max_drawdown: number;
  time_in_market: number;
  switches_per_year: number;
}

export interface Backtest {
  metrics: {
    backtest_period: [string, string];
    prediction: {
      days: number;
      base_rate: number;
      auc: number;
      threshold: number;
      up_calls: number;
      coverage: number;
      precision: number;
      edge: number;
      edge_z: number;
    };
    strategy: PerformanceStats;
    buy_and_hold: PerformanceStats;
  };
  equity_curve: { date: string; strategy: number; buy_hold: number }[];
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(BASE + path);
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? `${path} returned ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  prediction: () => get<Prediction>("/api/prediction"),
  model: (top = 10) => get<ModelInfo>(`/api/model?top=${top}`),
  backtest: (freq: "D" | "W" | "M" = "W") => get<Backtest>(`/api/backtest?freq=${freq}`),
};
