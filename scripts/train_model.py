"""Backtest the production model as a trading strategy, then train and save it.

Usage (from the project root):
    .venv/bin/python scripts/train_model.py            # uses cached data
    .venv/bin/python scripts/train_model.py --refresh  # re-download data first

Steps:
  1. Walk-forward backtest of the random forest from BACKTEST_START.
  2. Choose the threshold using only BACKTEST_START..SPLIT.
  3. Trade it from SPLIT onward against buy-and-hold (SPY with dividends,
     T-bill interest while in cash, COST_BPS per switch).
  4. Fit the model on all data and save the bundle to backend/model.pkl.
Writes reports/strategy_backtest.md and reports/equity_curve.csv.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.backtest import BACKTEST_START, SPLIT, honest_report, walk_forward  # noqa: E402
from src.data import load_raw  # noqa: E402
from src.features import build_features  # noqa: E402
from src.model import MODEL_PATH, make_model, predict_latest, save_bundle, train_bundle  # noqa: E402
from src.strategy import compare, run_strategy  # noqa: E402

HORIZON = 1
COST_BPS = 5.0

ROW_FORMATS = {
    "total_return": "{:.0%}", "cagr": "{:.1%}", "volatility": "{:.1%}",
    "sharpe": "{:.2f}", "max_drawdown": "{:.1%}", "time_in_market": "{:.0%}",
    "switches_per_year": "{:.0f}",
}
ROW_LABELS = {
    "total_return": "Total return", "cagr": "Annual return (CAGR)",
    "volatility": "Annual volatility", "sharpe": "Sharpe ratio",
    "max_drawdown": "Worst drawdown", "time_in_market": "Time in market",
    "switches_per_year": "Trades per year",
}


def pretty(table: pd.DataFrame) -> pd.DataFrame:
    out = table.copy().astype(object)
    for key, f in ROW_FORMATS.items():
        out.loc[key] = [f.format(v) for v in table.loc[key]]
    return out.rename(index=ROW_LABELS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="re-download data")
    args = parser.parse_args()

    raw = load_raw(refresh=args.refresh)
    data, features = build_features(raw, HORIZON)
    print(f"Data through {raw.index.max().date()}; backtesting from {BACKTEST_START}...")

    preds = walk_forward(data, features, make_model, BACKTEST_START, horizon=HORIZON)
    rep = honest_report(preds, SPLIT)
    threshold = rep["chosen_threshold"]
    test_preds = preds[preds.index >= pd.Timestamp(SPLIT)]

    test_run = run_strategy(test_preds["Proba"], raw, threshold, COST_BPS)
    test_table = compare(test_run)
    half_table = compare(run_strategy(test_preds["Proba"], raw, 0.5, COST_BPS))
    free_table = compare(run_strategy(test_preds["Proba"], raw, threshold, 0.0))

    start, end = test_run.index[0].date(), test_run.index[-1].date()
    print(f"\nThreshold chosen on {BACKTEST_START}..{SPLIT}: {threshold:.2f}")
    print(f"\nStrategy vs buy-and-hold, {start} to {end} ({COST_BPS:g} bps per trade):")
    print(pretty(test_table).to_string())

    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    test_run[["proba", "position", "strategy_equity", "buy_hold_equity"]].to_csv(
        reports / "equity_curve.csv", float_format="%.6f")
    t = rep["test_at_chosen"]
    (reports / "strategy_backtest.md").write_text(
        "# Strategy backtest\n\n"
        f"Random forest on the new features, next-day target, data through "
        f"{raw.index.max().date()}.\n\n"
        "**Rules.** At each close, hold SPY until the next close if the model's probability of "
        "an up day is at or above the threshold; otherwise hold cash earning the 13-week "
        f"T-bill rate. Each switch costs {COST_BPS:g} bps (0.05%). SPY returns include "
        "dividends. Taxes are ignored.\n\n"
        f"**No peeking.** The model is retrained every 250 trading days on earlier data only. "
        f"The threshold ({threshold:.2f}) was chosen on {BACKTEST_START} to {SPLIT}; "
        f"everything below is {start} to {end}, which the threshold never saw.\n\n"
        f"## Prediction quality ({start} to {end})\n\n"
        f"Up calls: {t['up_calls']} of {t['days']} days ({t['coverage']:.0%}). "
        f"Precision {t['precision']:.1%} vs base rate {t['base_rate']:.1%} "
        f"(edge {t['edge']:+.1%}, z = {t['edge_z']:.1f}). AUC {t['auc']:.3f}.\n\n"
        f"## Strategy vs buy-and-hold (threshold {threshold:.2f})\n\n"
        + pretty(test_table).to_markdown() + "\n\n"
        "## Sensitivity\n\n"
        f"Same period at a 0.50 threshold ({COST_BPS:g} bps):\n\n"
        + pretty(half_table).to_markdown() + "\n\n"
        f"Same period at {threshold:.2f} with zero trading costs:\n\n"
        + pretty(free_table).to_markdown() + "\n\n"
        "Daily equity curves are in `reports/equity_curve.csv`.\n"
    )

    metrics = {
        "backtest_period": [str(start), str(end)],
        "prediction": {k: float(v) for k, v in t.items()},
        "strategy": {k: float(v) for k, v in test_table["Strategy"].items()},
        "buy_and_hold": {k: float(v) for k, v in test_table["Buy and hold"].items()},
    }
    bundle = train_bundle(data, features, threshold, HORIZON, metrics)
    save_bundle(bundle)
    print(f"\nSaved model trained through {bundle['trained_through']} to "
          f"{MODEL_PATH.relative_to(ROOT)}")
    print("Latest prediction:", predict_latest(bundle, raw))


if __name__ == "__main__":
    main()
