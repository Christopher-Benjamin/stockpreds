"""Walk-forward backtesting and honest evaluation.

"Honest" here means:
  * every metric is shown next to the base rate (what always guessing "up"
    would score over the same days);
  * the decision threshold is chosen on an earlier validation period and
    then applied, unchanged, to a later test period;
  * the number of "up" calls is always reported, so a high precision on a
    handful of calls is not mistaken for a real result.
"""

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

BACKTEST_START = "2002-01-01"  # first out-of-sample day (about the notebook's start=3000)
SPLIT = "2014-01-01"           # thresholds are chosen before this and judged after it


def walk_forward(
    data: pd.DataFrame,
    features: list[str],
    make_model: Callable[[], object],
    start: str | pd.Timestamp,
    step: int = 250,
    horizon: int = 1,
) -> pd.DataFrame:
    """Retrain every `step` rows on all earlier data; predict the next block.

    Rows whose target looks past the start of the test block are purged from
    training (relevant when horizon > 1), so no future price leaks in.
    Returns a frame with Target and Proba for every test row.
    """
    data = data.dropna(subset=["Target"])
    first = data.index.searchsorted(pd.Timestamp(start))
    out = []
    for i in range(first, len(data), step):
        # Row j's target uses Close[j + horizon]; it is known at the close of
        # test day i only if j + horizon <= i.
        train = data.iloc[: i - horizon + 1]
        test = data.iloc[i : i + step]
        model = make_model()
        model.fit(train[features], train["Target"].astype(int))
        block = test[["Target"]].copy()
        block["Proba"] = model.predict_proba(test[features])[:, 1]
        out.append(block)
    return pd.concat(out)


def summarize(preds: pd.DataFrame, threshold: float = 0.5) -> dict:
    """Metrics for predictions at a threshold, with the always-up baseline."""
    y = preds["Target"].astype(int)
    calls = preds["Proba"] >= threshold
    base = y.mean()
    n_calls = int(calls.sum())
    precision = float(y[calls].mean()) if n_calls else float("nan")
    # Standard error of a hit rate over n_calls days if the model had no skill
    se = np.sqrt(base * (1 - base) / n_calls) if n_calls else float("nan")
    return {
        "days": len(y),
        "base_rate": base,
        "auc": roc_auc_score(y, preds["Proba"]),
        "threshold": threshold,
        "up_calls": n_calls,
        "coverage": n_calls / len(y),
        "precision": precision,
        "edge": precision - base,
        "edge_z": (precision - base) / se if n_calls else float("nan"),
    }


def pick_threshold(preds: pd.DataFrame, min_coverage: float = 0.10,
                   grid=np.arange(0.40, 0.701, 0.01)) -> float:
    """Threshold with the best precision that still calls >= min_coverage of days."""
    best_t, best_p = 0.5, -1.0
    for t in grid:
        calls = preds["Proba"] >= t
        if calls.mean() < min_coverage:
            continue
        p = preds.loc[calls, "Target"].mean()
        if p > best_p:
            best_t, best_p = float(t), p
    return round(best_t, 2)


def honest_report(preds: pd.DataFrame, split: str | pd.Timestamp) -> dict:
    """Pick the threshold before `split`, report the period from `split` on."""
    split = pd.Timestamp(split)
    val, test = preds[preds.index < split], preds[preds.index >= split]
    t = pick_threshold(val)
    return {
        "full_at_0.5": summarize(preds, 0.5),
        "test_at_0.5": summarize(test, 0.5),
        "chosen_threshold": t,
        "test_at_chosen": summarize(test, t),
    }
