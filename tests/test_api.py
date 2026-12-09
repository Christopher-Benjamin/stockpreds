"""API tests, run offline against a small model trained on synthetic data."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend import main  # noqa: E402
from src.features import build_features  # noqa: E402
from src.model import train_bundle  # noqa: E402

METRICS = {"strategy": {"sharpe": 0.5}, "buy_and_hold": {"sharpe": 0.7}}


@pytest.fixture(scope="module")
def bundle(raw):
    data, feats = build_features(raw, 1)
    return train_bundle(data, feats, threshold=0.5, horizon=1, metrics=METRICS)


@pytest.fixture(scope="module")
def curve():
    idx = pd.bdate_range("2024-01-01", periods=40)
    growth = np.linspace(1.0, 1.2, len(idx))
    return pd.DataFrame({"proba": 0.5, "position": 1.0, "strategy_equity": growth,
                         "buy_hold_equity": growth * 1.01}, index=idx)


@pytest.fixture
def client(raw, bundle, curve):
    main.app.dependency_overrides = {
        main.get_bundle: lambda: bundle,
        main.get_market_data: lambda: (raw, False),
        main.get_equity_curve: lambda: curve,
    }
    yield TestClient(main.app)
    main.app.dependency_overrides = {}


def test_health(client, bundle):
    body = client.get("/api/health").json()
    assert body == {"status": "ok", "model_trained_through": bundle["trained_through"]}


def test_prediction_uses_latest_day(client, raw):
    body = client.get("/api/prediction").json()
    assert body["date"] == raw.index[-1].date().isoformat()
    assert body["close"] == pytest.approx(raw["Close"].iloc[-1])
    assert 0 <= body["proba_up"] <= 1
    assert body["signal"] == ("long" if body["proba_up"] >= body["threshold"] else "cash")
    assert body["data_stale"] is False
    assert "Not financial advice" in body["disclaimer"]


def test_model_info_lists_top_features(client, bundle):
    body = client.get("/api/model", params={"top": 5}).json()
    importances = [f["importance"] for f in body["feature_importances"]]
    assert len(importances) == 5
    assert importances == sorted(importances, reverse=True)
    assert {f["feature"] for f in body["feature_importances"]} <= set(bundle["features"])
    assert body["model_type"] == "RandomForestClassifier"


def test_backtest_weekly_uses_real_trading_days(client, curve):
    body = client.get("/api/backtest", params={"freq": "W"}).json()
    dates = [p["date"] for p in body["equity_curve"]]
    assert len(dates) == 8  # 40 business days = 8 weeks
    assert set(dates) <= {d.date().isoformat() for d in curve.index}
    assert dates[-1] == curve.index[-1].date().isoformat()
    assert body["metrics"] == METRICS


def test_backtest_daily_and_bad_freq(client, curve):
    assert len(client.get("/api/backtest", params={"freq": "D"}).json()["equity_curve"]) == 40
    assert client.get("/api/backtest", params={"freq": "Y"}).status_code == 422


def test_market_data_falls_back_to_old_data_when_download_fails(monkeypatch, raw):
    market = main._MarketData()
    monkeypatch.setattr(main, "load_raw", lambda refresh=False: raw)
    assert market.get() == (raw, False)

    def fail(refresh=False):
        raise ConnectionError("Yahoo is down")

    market.fetched = datetime.now(timezone.utc) - timedelta(hours=2)  # cache expired
    monkeypatch.setattr(main, "load_raw", fail)
    df, stale = market.get()
    assert df is raw and stale is True


def test_market_data_unavailable_without_any_cache(monkeypatch, tmp_path):
    def fail(refresh=False):
        raise ConnectionError("Yahoo is down")

    monkeypatch.setattr(main, "load_raw", fail)
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "missing.csv")
    with pytest.raises(HTTPException) as err:
        main._MarketData().get()
    assert err.value.status_code == 503
