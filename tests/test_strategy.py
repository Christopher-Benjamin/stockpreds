"""Tests for the trading strategy's timing, cash interest and costs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.strategy import TRADING_DAYS, compare, run_strategy  # noqa: E402

IDX = pd.bdate_range("2020-01-01", periods=5)
RAW = pd.DataFrame({
    "SPY_TR": [100.0, 110.0, 99.0, 99.0, 108.9],  # +10%, -10%, 0%, +10%
    "IRX": [2.52] * 5,                              # 0.01% per day in cash
}, index=IDX)
CASH = 2.52 / 100 / TRADING_DAYS


def test_signal_earns_next_day_return_only():
    proba = pd.Series([0.9, 0.1, 0.9, 0.9, 0.9], index=IDX)
    df = run_strategy(proba, RAW, threshold=0.5, cost_bps=0)
    # The last day has no next close, so it is dropped
    assert list(df.index) == list(IDX[:4])
    # Long on day 0 earns day 1's +10%; cash on day 1 avoids day 2's -10%
    np.testing.assert_allclose(df["strategy_ret"], [0.10, CASH, 0.0, 0.10])
    np.testing.assert_allclose(df["buy_hold_ret"], [0.10, -0.10, 0.0, 0.10])


def test_costs_charged_on_every_switch():
    proba = pd.Series([0.9, 0.1, 0.9, 0.9, 0.9], index=IDX)
    free = run_strategy(proba, RAW, 0.5, cost_bps=0)
    paid = run_strategy(proba, RAW, 0.5, cost_bps=10)
    # Switches: buy on day 0, sell on day 1, buy on day 2, none on day 3
    np.testing.assert_allclose(free["strategy_ret"] - paid["strategy_ret"],
                               [0.001, 0.001, 0.001, 0.0])
    # Buy-and-hold pays once, on the first day
    np.testing.assert_allclose(free["buy_hold_ret"] - paid["buy_hold_ret"],
                               [0.001, 0, 0, 0])


def test_always_long_matches_buy_and_hold():
    proba = pd.Series(0.9, index=IDX)
    df = run_strategy(proba, RAW, 0.5, cost_bps=5)
    np.testing.assert_allclose(df["strategy_equity"], df["buy_hold_equity"])
    table = compare(df)
    assert table.loc["time_in_market", "Strategy"] == 1.0
    assert table.loc["total_return", "Strategy"] == pytest.approx(
        table.loc["total_return", "Buy and hold"])
