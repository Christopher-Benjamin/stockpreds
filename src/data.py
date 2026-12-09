"""Download and cache raw market data from Yahoo Finance.

Columns returned:
    Open, High, Low, Close, Volume  - S&P 500 (^GSPC) daily bars
    VIX                             - CBOE Volatility Index close (^VIX)
    TNX                             - 10-year Treasury yield, percent (^TNX)
    IRX                             - 13-week Treasury bill yield, percent (^IRX)
"""

from pathlib import Path

import pandas as pd
import yfinance as yf

CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "raw.csv"

# Extra series aligned onto S&P 500 trading days: (Yahoo ticker, column name)
EXTRA_SERIES = [("^VIX", "VIX"), ("^TNX", "TNX"), ("^IRX", "IRX")]


def _history(ticker: str) -> pd.DataFrame:
    hist = yf.Ticker(ticker).history(period="max", auto_adjust=False)
    if hist.empty:
        raise RuntimeError(f"No data returned from Yahoo Finance for {ticker}")
    # Make the index timezone-naive calendar dates so different tickers line up
    hist.index = pd.to_datetime(hist.index).tz_localize(None).normalize()
    return hist


def download_raw(start: str = "1985-01-01") -> pd.DataFrame:
    """Download S&P 500 bars plus VIX and Treasury yields, aligned by date."""
    df = _history("^GSPC")[["Open", "High", "Low", "Close", "Volume"]].copy()
    for ticker, name in EXTRA_SERIES:
        series = _history(ticker)["Close"].reindex(df.index)
        # Bond and stock market holidays differ slightly; carry the last
        # known value forward for at most a few days (never backward).
        df[name] = series.ffill(limit=5)
    return df.loc[start:]


def load_raw(refresh: bool = False, start: str = "1985-01-01") -> pd.DataFrame:
    """Return raw data, using the CSV cache in data/ unless refresh=True."""
    if CACHE_PATH.exists() and not refresh:
        return pd.read_csv(CACHE_PATH, index_col=0, parse_dates=True).loc[start:]
    df = download_raw(start)
    CACHE_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(CACHE_PATH)
    return df
