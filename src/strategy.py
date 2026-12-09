"""Turn model probabilities into a simple trading strategy and measure it.

Strategy: at each day's close, hold SPY until the next close if the model's
probability of an up day is at or above the threshold; otherwise sit in
cash earning the 13-week T-bill rate. Each switch between SPY and cash pays
a transaction cost.

Timing: row t's signal is known at the close of day t and earns the return
from close t to close t+1, so no future information is used. Returns come
from dividend-adjusted SPY, so buy-and-hold gets credit for dividends.
"""

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def run_strategy(proba: pd.Series, raw: pd.DataFrame, threshold: float,
                 cost_bps: float = 5.0) -> pd.DataFrame:
    """Daily positions, returns and equity curves for the strategy and buy-and-hold.

    proba:     model probability of an up day, indexed by signal date
    raw:       frame with SPY_TR (dividend-adjusted price) and IRX (T-bill yield, %)
    cost_bps:  cost per switch, in basis points of the account (5 = 0.05%)
    """
    price = raw["SPY_TR"]
    df = pd.DataFrame(index=proba.index)
    df["proba"] = proba
    df["position"] = (proba >= threshold).astype(float)
    df["asset_ret"] = (price.shift(-1) / price - 1).reindex(df.index)
    df["cash_ret"] = (raw["IRX"] / 100 / TRADING_DAYS).reindex(df.index)
    df = df.dropna()

    switches = df["position"].diff().abs()
    switches.iloc[0] = df["position"].iloc[0]  # entering on day one counts as a trade
    df["strategy_ret"] = (df["position"] * df["asset_ret"]
                          + (1 - df["position"]) * df["cash_ret"]
                          - switches * cost_bps / 1e4)
    df["buy_hold_ret"] = df["asset_ret"]
    df.iloc[0, df.columns.get_loc("buy_hold_ret")] -= cost_bps / 1e4  # one initial purchase
    df["strategy_equity"] = (1 + df["strategy_ret"]).cumprod()
    df["buy_hold_equity"] = (1 + df["buy_hold_ret"]).cumprod()
    df["switches"] = switches
    return df


def performance(returns: pd.Series, cash_ret: pd.Series) -> dict:
    """Annualized growth, volatility, Sharpe ratio and worst drawdown."""
    equity = (1 + returns).cumprod()
    years = len(returns) / TRADING_DAYS
    excess = returns - cash_ret
    return {
        "total_return": equity.iloc[-1] - 1,
        "cagr": equity.iloc[-1] ** (1 / years) - 1,
        "volatility": returns.std() * np.sqrt(TRADING_DAYS),
        "sharpe": excess.mean() / excess.std() * np.sqrt(TRADING_DAYS),
        "max_drawdown": (equity / equity.cummax() - 1).min(),
    }


def compare(df: pd.DataFrame) -> pd.DataFrame:
    """Side-by-side stats for the strategy and buy-and-hold over df's period."""
    years = len(df) / TRADING_DAYS
    strat = performance(df["strategy_ret"], df["cash_ret"])
    strat["time_in_market"] = df["position"].mean()
    strat["switches_per_year"] = df["switches"].sum() / years
    hold = performance(df["buy_hold_ret"], df["cash_ret"])
    hold["time_in_market"] = 1.0
    hold["switches_per_year"] = 1 / years
    return pd.DataFrame({"Strategy": strat, "Buy and hold": hold})
