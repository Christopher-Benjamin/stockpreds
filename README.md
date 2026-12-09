# S&P 500 Direction Predictor

**Author:**

Christopher Benjamin

Computer Science B.S. student @ University of California, Irvine

---

A full-stack machine learning project that estimates whether the **S&P 500 will close higher tomorrow**, tests that honestly against simply holding the index, and serves the daily signal through a FastAPI backend and a React dashboard.

![Dashboard showing the next-day signal, a probability gauge, backtest results and a growth-of-$1 chart](docs/dashboard.png)

---

## Overview

- **Data:** daily data from Yahoo Finance (via `yfinance`) since 1985: S&P 500 (`^GSPC`) prices, the VIX volatility index, 10-year and 3-month Treasury yields, and SPY with dividends (used to measure trading returns).
- **Target:** 1 if the next day's close is higher than today's, otherwise 0.
- **Model:** a random forest that outputs the probability of an up day.
- **Strategy:** hold the S&P 500 (SPY) for the next day when that probability is at least 57%; otherwise hold Treasury bills.
- **Stack:** Python (pandas, scikit-learn), FastAPI, React + TypeScript.

---

## Features & Engineering

The model uses 35 features, built in `src/features.py`:

| Category | Features |
|---|---|
| **Returns & daily bar** | 1-, 5- and 20-day returns; the day's high–low range; the opening gap; where the close sits within the day's range |
| **Volume** | Volume relative to its 20-day average |
| **Volatility** | 10-, 20- and 60-day realized volatility; short- vs long-term volatility |
| **Trend & mean reversion** | Close vs its 2-, 5-, 60-, 250- and 1000-day averages; share of up days over the same windows; 14-day RSI; distance from the 1-year high |
| **VIX (fear)** | Level; 1- and 5-day change; z-score vs its 1-year average; short- vs long-term level; its own volatility; VIX minus realized volatility |
| **Interest rates** | 5- and 20-day change in the 10-year yield; 10-year minus 3-month yield |
| **Calendar** | Day of week, month |

Two rules shape the features:

- **No raw price or volume levels.** The S&P 500 rose from about 200 to about 7,000 over the data, and a tree model cannot handle levels it never saw in training. Every feature is a return, ratio, z-score or spread instead. The original notebook model used raw prices and had no predictive skill (AUC 0.500).
- **No future data.** Each feature for day *t* uses only data known at that day's close. `tests/test_features.py` checks this by confirming that removing later data never changes an earlier day's features.

---

## Modeling Pipeline

- **Models compared** (`scripts/compare_models.py`): logistic regression, random forest and gradient boosting, each on next-day and 5-day targets, plus the original notebook model as a reference. Hyperparameters were fixed in advance, not tuned on the test period.
- **Chosen model:** a random forest (300 trees, at least 50 samples per leaf) on the next-day target, which had the largest out-of-sample edge.
- **Metrics:**
  - AUC, which doesn't depend on a threshold.
  - Precision of "up" calls compared with the **base rate** (how often the market actually rose, i.e. the score of always guessing "up").
  - The number of calls, and a z-score for the edge, so a lucky handful of calls can't pass as a result.
- **Threshold:** chosen on 2002–2013 (the best precision while still calling at least 10% of days), then applied unchanged from 2014 on.
- **Production model:** retrained on all data and saved to `backend/model.pkl` together with its feature list, threshold, training date and backtest metrics (`scripts/train_model.py`).

---

## Backtesting Framework

**Walk-forward prediction** (`src/backtest.py`):

1. Starting in 2002, train on all earlier data.
2. Predict the next 250 trading days.
3. Add those days to the training data, retrain, and repeat up to today.

For multi-day targets, training rows whose outcome overlaps the test period are dropped, so no future prices leak in.

**Trading simulation** (`src/strategy.py`): each day's signal, known at the close, decides whether to hold SPY or Treasury bills until the next close. Returns include dividends and T-bill interest, and each switch costs 0.05%. The strategy is compared with buy-and-hold over the same days.

The original exploration is kept in `sp500.ipynb`.

---

## Results

Walk-forward backtest, 2014 to December 2026. The decision threshold was chosen on 2002–2013 only, so these results come from data the model and threshold never saw.

| | Model | Always guess "up" |
|---|---|---|
| Precision of "up" calls | 58.4% (493 calls) | 54.1% |

| Strategy (hold SPY when the model says "up", otherwise T-bills) | Strategy | Buy and hold |
|---|---|---|
| Annual return | 6.4% | 13.1% |
| Sharpe ratio | 0.51 | 0.69 |
| Sharpe ratio, no trading costs | 0.78 | 0.69 |
| Worst drawdown | −12.1% | −33.7% |

The model has a small edge: its "up" calls beat the base rate, and before costs the strategy has a better risk-adjusted return than buy-and-hold. About 49 trades a year at 0.05% each cancel that edge, so the strategy does not beat buy-and-hold after realistic costs. The original notebook model, which used raw price levels, had no skill at all (AUC 0.500).

Full details: [model comparison](reports/model_comparison.md) · [strategy backtest](reports/strategy_backtest.md)

---

## Project structure

| Path | Purpose |
|---|---|
| `sp500.ipynb` | Original exploration notebook |
| `src/data.py` | Downloads and caches S&P 500, VIX, Treasury yields and SPY from Yahoo Finance |
| `src/features.py` | Builds features (returns, volatility, trend, VIX, rates); no feature uses future data |
| `src/backtest.py` | Walk-forward backtest and evaluation against the base rate |
| `src/strategy.py` | Trading simulation vs buy-and-hold, with dividends, T-bill interest and costs |
| `src/model.py` | Production model: train, save, load and predict |
| `scripts/compare_models.py` | Compares models and feature sets → `reports/model_comparison.md` |
| `scripts/train_model.py` | Backtests, trains and saves the production model → `backend/model.pkl` |
| `backend/main.py` | FastAPI server |
| `frontend/` | React + TypeScript dashboard (Vite) |
| `tests/` | Leakage, strategy and API tests |

---

## Running it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest              # run the tests
.venv/bin/python scripts/train_model.py --refresh   # download data, backtest, save the model
.venv/bin/uvicorn backend.main:app --reload         # start the API at http://localhost:8000
```

### Dashboard

With the API running, in a second terminal:

```bash
cd frontend
npm install
npm run dev        # open http://localhost:5173
```

The dashboard shows the latest prediction, the backtest's growth of $1 against buy-and-hold, the strategy statistics and the model's most important features. In development, Vite forwards `/api` requests to the API on port 8000. For a deployed build, set `VITE_API_URL` to the API's address before `npm run build`, and add the site's address to the API's `ALLOWED_ORIGINS`.

### API

Interactive documentation is at `http://localhost:8000/docs`.

| Endpoint | Returns |
|---|---|
| `GET /api/prediction` | Probability that the next close is higher, and the signal (`long` or `cash`), from the latest completed trading day |
| `GET /api/model` | Threshold, training date and feature importances |
| `GET /api/backtest?freq=W` | Backtest metrics and equity curves (`D`, `W` or `M` spacing) |
| `GET /api/health` | Status and the model's training date |

The server downloads market data itself (at most once an hour) and builds features with the same code used in training, so callers never send features.

---

*Educational project. Not financial advice.*
