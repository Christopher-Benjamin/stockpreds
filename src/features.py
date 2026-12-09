"""Feature engineering for the S&P 500 direction model.

Every feature on row t uses only data known at the close of day t, so the
model can be run after the close to predict the next `horizon` days.

The target on row t is 1 if Close[t + horizon] > Close[t], else 0. It is NaN
for the last `horizon` rows (the future is unknown); those rows are still
returned because they are exactly the rows a live prediction needs.
"""

import numpy as np
import pandas as pd

RATIO_HORIZONS = [2, 5, 60, 250, 1000]

# Features used by the original notebook model, kept for comparison only.
LEGACY_FEATURES = (
    ["Close", "Volume", "Open", "High", "Low",
     "Fear_Zscore", "Fear_High", "Fear_STLT_diff"]
    + [f"{kind}_{h}" for h in RATIO_HORIZONS for kind in ("Close_Ratio", "Trend")]
)


def make_target(close: pd.Series, horizon: int = 1) -> pd.Series:
    future = close.shift(-horizon)
    return (future > close).astype(float).where(future.notna())


def _rsi(close: pd.Series, window: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / window, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / window, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def build_features(raw: pd.DataFrame, horizon: int = 1) -> tuple[pd.DataFrame, list[str]]:
    """Return (frame with features + Close + Target, list of feature names).

    No feature uses a raw price or volume level: the S&P went from ~200 to
    ~7000 over the data, and tree models cannot handle levels they never saw
    in training. Everything is a return, ratio, z-score or spread instead.
    """
    close, high, low, open_ = raw["Close"], raw["High"], raw["Low"], raw["Open"]
    logret = np.log(close).diff()
    up_day = (close > close.shift(1)).astype(float)

    f = pd.DataFrame(index=raw.index)

    # --- Returns and daily bar shape ---
    for n in (1, 5, 20):
        f[f"ret_{n}"] = np.log(close / close.shift(n))
    f["range_pct"] = (high - low) / close
    f["gap"] = open_ / close.shift(1) - 1
    bar_range = (high - low).where(high > low)
    f["close_pos"] = ((close - low) / bar_range).fillna(0.5)  # 0 = closed at low, 1 = at high

    # --- Volume relative to its own recent history ---
    f["vol_ratio_20"] = raw["Volume"] / raw["Volume"].rolling(20).mean()

    # --- Realized volatility (annualized, percent) ---
    for n in (10, 20, 60):
        f[f"rv_{n}"] = logret.rolling(n).std() * np.sqrt(252) * 100
    f["rv_ratio"] = f["rv_10"] / f["rv_60"]

    # --- Trend / mean reversion (same idea as the notebook, scale-free) ---
    for h in RATIO_HORIZONS:
        f[f"close_ratio_{h}"] = close / close.rolling(h).mean()
        f[f"trend_{h}"] = up_day.rolling(h).mean()  # share of up days
    f["rsi_14"] = _rsi(close)
    f["drawdown_252"] = close / close.rolling(252).max() - 1

    # --- VIX / fear ---
    vix = raw["VIX"]
    vix_mean_252 = vix.rolling(252, min_periods=20).mean()
    f["vix"] = vix
    f["vix_chg_1"] = vix.pct_change(fill_method=None)
    f["vix_chg_5"] = vix.pct_change(5, fill_method=None)
    f["vix_z_252"] = (vix - vix_mean_252) / vix.rolling(252, min_periods=20).std()
    f["vix_stlt"] = vix.rolling(5).mean() - vix_mean_252
    f["vix_vol_21"] = f["vix_chg_1"].rolling(21).std()
    f["vix_minus_rv"] = vix - f["rv_20"]  # implied minus realized volatility

    # --- Interest rates ---
    f["tnx_chg_5"] = raw["TNX"].diff(5)
    f["tnx_chg_20"] = raw["TNX"].diff(20)
    f["term_spread"] = raw["TNX"] - raw["IRX"]

    # --- Calendar ---
    f["dow"] = raw.index.dayofweek
    f["month"] = raw.index.month

    features = list(f.columns)
    f["Close"] = close
    f["Target"] = make_target(close, horizon)
    # Drop warm-up rows where any feature is still undefined; keep rows
    # whose Target is NaN (the most recent days).
    f = f.replace([np.inf, -np.inf], np.nan).dropna(subset=features)
    return f, features


def build_legacy_features(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Reproduce the notebook's original 18 predictors (next-day target only)."""
    df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
    vix = raw["VIX"]
    vix_mean_252 = vix.rolling(252, min_periods=20).mean()
    df["Fear_Zscore"] = (vix - vix_mean_252) / vix.rolling(252, min_periods=20).std()
    df["Fear_High"] = (vix > 20).astype(int)
    df["Fear_STLT_diff"] = vix.rolling(5, min_periods=1).mean() - vix_mean_252
    up_day = (df["Close"] > df["Close"].shift(1)).astype(float)
    for h in RATIO_HORIZONS:
        df[f"Close_Ratio_{h}"] = df["Close"] / df["Close"].rolling(h).mean()
        df[f"Trend_{h}"] = up_day.rolling(h).sum()
    df["Target"] = make_target(df["Close"], 1)
    df = df.dropna(subset=LEGACY_FEATURES)
    return df, list(LEGACY_FEATURES)
