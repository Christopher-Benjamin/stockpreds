"""The production model: definition, saving/loading, and live prediction.

The saved file (backend/model.pkl) is a dict "bundle" holding everything the
API needs, so the model can never be used with the wrong features or threshold:
    model, features, threshold, horizon, trained_through, metrics, sklearn_version
"""

from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier

from src.features import build_features

MODEL_PATH = Path(__file__).resolve().parent.parent / "backend" / "model.pkl"


def make_model() -> RandomForestClassifier:
    """Random forest chosen in scripts/compare_models.py (fixed, not tuned on the backtest)."""
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=50,
                                  max_features="sqrt", random_state=1, n_jobs=-1)


def train_bundle(data: pd.DataFrame, features: list[str], threshold: float,
                 horizon: int, metrics: dict) -> dict:
    """Fit on every row with a known target and package it for saving."""
    labeled = data.dropna(subset=["Target"])
    model = make_model()
    model.fit(labeled[features], labeled["Target"].astype(int))
    return {
        "model": model,
        "features": list(features),
        "threshold": float(threshold),
        "horizon": int(horizon),
        "trained_through": labeled.index[-1].date().isoformat(),
        "metrics": metrics,
        "sklearn_version": sklearn.__version__,
    }


def save_bundle(bundle: dict, path: Path = MODEL_PATH) -> None:
    joblib.dump(bundle, path, compress=3)


def load_bundle(path: Path = MODEL_PATH) -> dict:
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or "features" not in bundle:
        raise ValueError(f"{path} is not a model bundle; run scripts/train_model.py")
    return bundle


def predict_latest(bundle: dict, raw: pd.DataFrame) -> dict:
    """Prediction for the most recent day in raw (should be after the close)."""
    data, _ = build_features(raw, bundle["horizon"])
    row = data.iloc[[-1]]
    proba = float(bundle["model"].predict_proba(row[bundle["features"]])[0, 1])
    return {
        "date": row.index[0].date().isoformat(),
        "close": float(row["Close"].iloc[0]),
        "proba_up": proba,
        "threshold": bundle["threshold"],
        "signal": "long" if proba >= bundle["threshold"] else "cash",
        "horizon_days": bundle["horizon"],
    }
