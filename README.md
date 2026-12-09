# S&P 500 Direction Predictor

**Author:**

Christopher Benjamin

Computer Science B.S. student @ University of California, Irvine

---

A machine learning project that forecasts **next-day S&P 500 movement** (up or down) using historical market data and volatility indicators.  
The model combines **technical**, **trend**, and **sentiment (VIX/Fear Index)** features to evaluate directional probabilities with walk-forward backtesting.

---

## Overview

This notebook builds and evaluates predictive models for the S&P 500 index (^GSPC) using a data-driven, time-aware pipeline:

- **Data Source:** Yahoo Finance (via `yfinance`)
- **Features:**  
  - OHLCV data (Open, High, Low, Close, Volume)  
  - VIX-based “Fear Index” metrics (z-score, high-vol indicator, short/long-term spread)  
  - Rolling ratios and trend counts over multiple horizons  
- **Target:** Binary variable — 1 if the next day’s close > today’s, else 0

---

## Features & Engineering

| Category | Description |
|-----------|-------------|
| **Price Ratios** | Close price divided by its rolling mean across 2, 5, 60, 250, and 1000 days |
| **Trend Counts** | Number of recent up-days in the same windows |
| **Fear Index** | Derived from VIX: z-score deviation, short-term vs long-term difference, and “high-vol” flag |
| **Base Inputs** | Close, Volume, Open, High, Low |

---

## Modeling Pipeline

- **Algorithms:**  
  - Random Forest Classifier (tuned via GridSearchCV)  
  - Logistic Regression baseline  
- **Evaluation:**  
  - Walk-forward cross-validation using `TimeSeriesSplit`  
  - Precision, recall, and F1 metrics across probability thresholds  
- **Key Metric:**  
  - *Precision on out-of-sample predictions* — headline measure of model success  

---

## Backtesting Framework

The project uses a **rolling (walk-forward) backtest**:
1. Train on all available data up to a point (`start` index).  
2. Test on the following `step`-sized window (e.g., 250 days).  
3. Expand training window and repeat.  

This prevents data leakage and simulates real-world deployment.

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
