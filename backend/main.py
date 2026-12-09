"""FastAPI backend for the S&P 500 direction model.

Run from the project root:
    .venv/bin/uvicorn backend.main:app --reload

Endpoints (interactive docs at /docs):
    GET /api/health      - is the API up, and which model is loaded
    GET /api/prediction  - today's signal from the latest completed trading day
    GET /api/model       - model settings and feature importances
    GET /api/backtest    - backtest metrics and equity curves for charts

The model never takes features from the caller: the server downloads market
data itself and builds features with the same code used in training.
"""

import logging
import os
import sys
import threading
from datetime import datetime, timedelta, timezone
from functools import cache
from pathlib import Path
from typing import Literal

import pandas as pd
import sklearn
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data import CACHE_PATH, load_raw  # noqa: E402
from src.model import MODEL_PATH, load_bundle, predict_latest  # noqa: E402

log = logging.getLogger("stockpreds")

EQUITY_PATH = ROOT / "reports" / "equity_curve.csv"
DATA_TTL = timedelta(hours=1)  # re-download market data at most this often
DISCLAIMER = "Educational project. Not financial advice."

# Frontend dev servers allowed to call the API; override with a comma-separated list.
ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"
).split(",")


# ---------- Response schemas (also drive the docs at /docs) ----------

class Health(BaseModel):
    status: str
    model_trained_through: str


class Prediction(BaseModel):
    date: str               # trading day the prediction is made from (after its close)
    close: float            # S&P 500 close on that day
    proba_up: float         # model probability the next close is higher
    threshold: float
    signal: Literal["long", "cash"]
    horizon_days: int
    data_stale: bool        # True if fresh data could not be downloaded
    model_trained_through: str
    disclaimer: str


class FeatureImportance(BaseModel):
    feature: str
    importance: float


class ModelInfo(BaseModel):
    model_type: str
    threshold: float
    horizon_days: int
    trained_through: str
    sklearn_version: str
    feature_importances: list[FeatureImportance]


class EquityPoint(BaseModel):
    date: str
    strategy: float
    buy_hold: float


class Backtest(BaseModel):
    metrics: dict
    equity_curve: list[EquityPoint]


# ---------- Dependencies (overridden in tests) ----------

@cache
def get_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise HTTPException(503, "No model found; run scripts/train_model.py")
    bundle = load_bundle()
    if bundle.get("sklearn_version") != sklearn.__version__:
        log.warning("Model saved with scikit-learn %s but %s is installed",
                    bundle.get("sklearn_version"), sklearn.__version__)
    return bundle


class _MarketData:
    """Market data kept in memory and refreshed from Yahoo at most every DATA_TTL."""

    def __init__(self):
        self.df: pd.DataFrame | None = None
        self.fetched: datetime | None = None
        self.lock = threading.Lock()

    def get(self) -> tuple[pd.DataFrame, bool]:
        """Return (data, stale). Falls back to older data if the download fails."""
        with self.lock:
            now = datetime.now(timezone.utc)
            if self.df is not None and now - self.fetched < DATA_TTL:
                return self.df, False
            try:
                self.df, self.fetched = load_raw(refresh=True), now
                return self.df, False
            except Exception:
                log.exception("Market data download failed")
                if self.df is None and CACHE_PATH.exists():
                    self.df = load_raw(refresh=False)
                    self.fetched = now - DATA_TTL  # retry on the next request
                if self.df is None:
                    raise HTTPException(503, "Market data is unavailable right now")
                return self.df, True


_market = _MarketData()


def get_market_data() -> tuple[pd.DataFrame, bool]:
    return _market.get()


@cache
def get_equity_curve() -> pd.DataFrame:
    if not EQUITY_PATH.exists():
        raise HTTPException(404, "No backtest found; run scripts/train_model.py")
    return pd.read_csv(EQUITY_PATH, index_col=0, parse_dates=True)


# ---------- App ----------

app = FastAPI(title="S&P 500 Direction Predictor", description=DISCLAIMER)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/api/health", response_model=Health)
def health(bundle: dict = Depends(get_bundle)):
    return Health(status="ok", model_trained_through=bundle["trained_through"])


@app.get("/api/prediction", response_model=Prediction)
def prediction(bundle: dict = Depends(get_bundle),
               market: tuple[pd.DataFrame, bool] = Depends(get_market_data)):
    raw, stale = market
    pred = predict_latest(bundle, raw)
    return Prediction(**pred, data_stale=stale,
                      model_trained_through=bundle["trained_through"],
                      disclaimer=DISCLAIMER)


@app.get("/api/model", response_model=ModelInfo)
def model_info(top: int = Query(15, ge=1, le=100, description="number of features to list"),
               bundle: dict = Depends(get_bundle)):
    importances = sorted(zip(bundle["features"], bundle["model"].feature_importances_),
                         key=lambda pair: pair[1], reverse=True)[:top]
    return ModelInfo(
        model_type=type(bundle["model"]).__name__,
        threshold=bundle["threshold"],
        horizon_days=bundle["horizon"],
        trained_through=bundle["trained_through"],
        sklearn_version=bundle["sklearn_version"],
        feature_importances=[FeatureImportance(feature=f, importance=float(i))
                             for f, i in importances],
    )


@app.get("/api/backtest", response_model=Backtest)
def backtest(freq: Literal["D", "W", "M"] = Query("W", description="equity curve spacing: "
                                                   "daily, weekly or monthly"),
             bundle: dict = Depends(get_bundle),
             curve: pd.DataFrame = Depends(get_equity_curve)):
    rule = {"D": None, "W": "W-FRI", "M": "ME"}[freq]
    # Keep the last real trading day of each week/month (not the period's end label)
    points = curve if rule is None else curve.groupby(pd.Grouper(freq=rule)).tail(1)
    return Backtest(
        metrics=bundle["metrics"],
        equity_curve=[EquityPoint(date=d.date().isoformat(), strategy=row.strategy_equity,
                                  buy_hold=row.buy_hold_equity)
                      for d, row in points.iterrows()],
    )
