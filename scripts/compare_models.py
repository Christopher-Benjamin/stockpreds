"""Compare the original notebook model with the new features, honestly.

Usage (from the project root):
    .venv/bin/python scripts/compare_models.py            # uses cached data
    .venv/bin/python scripts/compare_models.py --refresh  # re-download data

Every model is backtested walk-forward over the same days. Hyperparameters
are fixed up front (not tuned on the backtest period). Thresholds other than
0.5 are chosen on BACKTEST_START..SPLIT and reported on SPLIT..today.
Results are printed and written to reports/model_comparison.md.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.backtest import honest_report, summarize, walk_forward  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.features import build_features, build_legacy_features  # noqa: E402

BACKTEST_START = "2002-01-01"  # about where the notebook's start=3000 lands
SPLIT = "2014-01-01"           # thresholds chosen before this, reported after


def original_rf():
    # The notebook's grid-search winner
    return RandomForestClassifier(n_estimators=120, min_samples_split=100,
                                  random_state=1, n_jobs=-1)


def logistic():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))


def random_forest():
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=50,
                                  max_features="sqrt", random_state=1, n_jobs=-1)


def gradient_boosting():
    return HistGradientBoostingClassifier(learning_rate=0.03, max_iter=200,
                                          max_leaf_nodes=15, min_samples_leaf=200,
                                          l2_regularization=1.0, random_state=1)


def fmt(x, pct=True):
    if pd.isna(x):
        return "n/a"
    return f"{x:.1%}" if pct else f"{x:.3f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="re-download data")
    args = parser.parse_args()

    raw = load_raw(refresh=args.refresh)
    print(f"Data: {raw.index.min().date()} to {raw.index.max().date()} ({len(raw)} days)")

    legacy, legacy_feats = build_legacy_features(raw)
    runs = [("Original notebook RF", "original", 1, legacy, legacy_feats, original_rf)]
    for horizon in (1, 5):
        data, feats = build_features(raw, horizon)
        for name, factory in [("Logistic", logistic), ("Random forest", random_forest),
                              ("Gradient boosting", gradient_boosting)]:
            runs.append((name, "new", horizon, data, feats, factory))

    rows, original_at_06 = [], None
    for name, feat_set, horizon, data, feats, factory in runs:
        print(f"Backtesting {name} ({feat_set} features, {horizon}-day target)...")
        preds = walk_forward(data, feats, factory, BACKTEST_START, horizon=horizon)
        rep = honest_report(preds, SPLIT)
        if feat_set == "original":
            original_at_06 = summarize(preds, 0.60)
        full, test, chosen = rep["full_at_0.5"], rep["test_at_0.5"], rep["test_at_chosen"]
        rows.append({
            "Model": name,
            "Features": feat_set,
            "Target": f"{horizon}-day",
            "AUC": fmt(full["auc"], pct=False),
            "Base rate": fmt(full["base_rate"]),
            "Precision @0.5": fmt(full["precision"]),
            "Edge @0.5": fmt(full["edge"]),
            "Up calls @0.5": f"{full['up_calls']}/{full['days']}",
            "Test thr.": f"{rep['chosen_threshold']:.2f}",
            "Test base": fmt(test["base_rate"]),
            "Test precision": fmt(chosen["precision"]),
            "Test edge": fmt(chosen["edge"]),
            "Test up calls": f"{chosen['up_calls']}/{chosen['days']}",
            "Test z": "n/a" if pd.isna(chosen["edge_z"]) else f"{chosen['edge_z']:.1f}",
        })

    table = pd.DataFrame(rows)
    print()
    print(table.to_string(index=False))
    print(f"\nOriginal RF at the notebook's 0.60 threshold: precision "
          f"{fmt(original_at_06['precision'])} on {original_at_06['up_calls']} calls "
          f"vs base rate {fmt(original_at_06['base_rate'])}")

    report = ROOT / "reports" / "model_comparison.md"
    report.parent.mkdir(exist_ok=True)
    report.write_text(
        "# Model comparison (walk-forward backtest)\n\n"
        f"Data through {raw.index.max().date()}. Backtest from {BACKTEST_START}, "
        "retraining every 250 trading days on all earlier data.\n\n"
        "- **AUC**: 0.5 = no skill, threshold-free.\n"
        "- **Base rate**: share of days the market actually went up, i.e. the precision "
        "of always predicting \"up\". **Edge** = precision minus base rate.\n"
        f"- **Test** columns: threshold chosen on {BACKTEST_START}–{SPLIT} "
        f"(best precision with at least 10% of days called), then applied to {SPLIT} onward.\n"
        "- **Test z**: test edge divided by its standard error if the model had no skill. "
        "Around 2 or more is worth a second look; below that it is indistinguishable from luck.\n"
        "- 5-day targets overlap from day to day, so their results are noisier than they look.\n\n"
        + table.to_markdown(index=False) + "\n\n"
        f"Original RF at the notebook's 0.60 threshold: precision "
        f"{fmt(original_at_06['precision'])} on {original_at_06['up_calls']} calls vs base rate "
        f"{fmt(original_at_06['base_rate'])}.\n"
    )
    print(f"\nWrote {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
