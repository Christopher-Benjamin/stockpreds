"""Leakage tests: a feature for day D must not change when data after D is removed."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.features import build_features, build_legacy_features  # noqa: E402


@pytest.fixture(scope="module")
def raw():
    """Synthetic random-walk market data, so tests run offline."""
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("1990-01-01", periods=2500)
    close = 300 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(idx))))
    open_ = close * (1 + rng.normal(0, 0.003, len(idx)))
    return pd.DataFrame({
        "Open": open_,
        "High": np.maximum(open_, close) * (1 + rng.uniform(0, 0.01, len(idx))),
        "Low": np.minimum(open_, close) * (1 - rng.uniform(0, 0.01, len(idx))),
        "Close": close,
        "Volume": rng.uniform(1e8, 5e9, len(idx)),
        "VIX": 15 + 10 * rng.random(len(idx)),
        "TNX": 4 + np.cumsum(rng.normal(0, 0.03, len(idx))),
        "IRX": 3 + np.cumsum(rng.normal(0, 0.03, len(idx))),
    }, index=idx)


@pytest.mark.parametrize("horizon", [1, 5])
def test_features_use_only_past_data(raw, horizon):
    full, feats = build_features(raw, horizon)
    for cut in (1500, 2000, 2499):
        day = raw.index[cut]
        part, _ = build_features(raw.iloc[: cut + 1], horizon)
        pd.testing.assert_series_equal(full.loc[day, feats], part.loc[day, feats])


def test_legacy_features_use_only_past_data(raw):
    full, feats = build_legacy_features(raw)
    day = raw.index[2000]
    part, _ = build_legacy_features(raw.iloc[:2001])
    pd.testing.assert_series_equal(full.loc[day, feats], part.loc[day, feats])


@pytest.mark.parametrize("horizon", [1, 5])
def test_target_matches_future_close_and_latest_rows_kept(raw, horizon):
    full, _ = build_features(raw, horizon)
    assert full["Target"].tail(horizon).isna().all()  # future unknown, row still present
    known = full.dropna(subset=["Target"])
    future = raw["Close"].shift(-horizon).reindex(known.index)
    expected = (future > known["Close"]).astype(float)
    pd.testing.assert_series_equal(known["Target"], expected, check_names=False)


def test_no_raw_price_levels_in_features(raw):
    _, feats = build_features(raw)
    assert not {"Open", "High", "Low", "Close", "Volume"} & set(feats)
