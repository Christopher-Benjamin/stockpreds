"""Download and cache raw market data from Yahoo Finance.

Columns returned:
    Open, High, Low, Close, Volume  - S&P 500 (^GSPC) daily bars
    VIX                             - CBOE Volatility Index close (^VIX)
    TNX                             - 10-year Treasury yield, percent (^TNX)
    IRX                             - 13-week Treasury bill yield, percent (^IRX)
    SPY_TR                          - SPY ETF price adjusted for dividends (total
                                      return), used to measure trading returns
"""

from datetime import time
from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "raw.csv"

# Extra series aligned onto S&P 500 trading days:
# (Yahoo ticker, column name, adjust close for dividends)
EXTRA_SERIES = [
    ("^VIX", "VIX", False),
    ("^TNX", "TNX", False),
    ("^IRX", "IRX", False),
    ("SPY", "SPY_TR", True),
]
COLUMNS = ["Open", "High", "Low", "Close", "Volume"] + [name for _, name, _ in EXTRA_SERIES]


def _history(ticker: str, adjust: bool = False) -> pd.DataFrame:
    hist = yf.Ticker(ticker).history(period="max", auto_adjust=adjust)
    if hist.empty:
        raise RuntimeError(f"No data returned from Yahoo Finance for {ticker}")
    # Make the index timezone-naive calendar dates so different tickers line up
    hist.index = pd.to_datetime(hist.index).tz_localize(None).normalize()
    return hist


def _drop_unfinished_day(df: pd.DataFrame) -> pd.DataFrame:
    """Remove today's row if the US market has not closed yet.

    During trading hours Yahoo returns a partial bar for today; its "Close" is
    just the latest price, which would corrupt both features and labels.
    """
    now = pd.Timestamp.now(tz="America/New_York")
    today = now.normalize().tz_localize(None)
    if len(df) and df.index[-1] == today and now.time() < time(16, 15):
        return df.iloc[:-1]
    return df


def download_raw(start: str = "1985-01-01") -> pd.DataFrame:
    """Download S&P 500 bars plus VIX, Treasury yields and SPY, aligned by date."""
    df = _history("^GSPC")[["Open", "High", "Low", "Close", "Volume"]].copy()
    for ticker, name, adjust in EXTRA_SERIES:
        series = _history(ticker, adjust)["Close"].reindex(df.index)
        # Bond and stock market holidays differ slightly; carry the last
        # known value forward for at most a few days (never backward).
        df[name] = series.ffill(limit=5)
    return _drop_unfinished_day(df.loc[start:])


def load_raw(refresh: bool = False, start: str = "1985-01-01") -> pd.DataFrame:
    """Return raw data, using the CSV cache in data/ unless refresh=True."""
    if CACHE_PATH.exists() and not refresh:
        cached = pd.read_csv(CACHE_PATH, index_col=0, parse_dates=True)
        if set(COLUMNS) <= set(cached.columns):  # otherwise the cache is outdated
            return cached.loc[start:]
    df = download_raw(start)
    CACHE_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(CACHE_PATH)
    return df
