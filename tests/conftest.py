"""Shared test fixtures."""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session")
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
