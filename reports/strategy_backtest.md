# Strategy backtest

Random forest on the new features, next-day target, data through 2026-12-08.

**Rules.** At each close, hold SPY until the next close if the model's probability of an up day is at or above the threshold; otherwise hold cash earning the 13-week T-bill rate. Each switch costs 5 bps (0.05%). SPY returns include dividends. Taxes are ignored.

**No peeking.** The model is retrained every 250 trading days on earlier data only. The threshold (0.57) was chosen on 2002-01-01 to 2014-01-01; everything below is 2014-01-02 to 2026-12-07, which the threshold never saw.

## Prediction quality (2014-01-02 to 2026-12-07)

Up calls: 493 of 3252 days (15%). Precision 58.4% vs base rate 54.1% (edge +4.4%, z = 1.9). AUC 0.514.

## Strategy vs buy-and-hold (threshold 0.57)

|                      | Strategy   | Buy and hold   |
|:---------------------|:-----------|:---------------|
| Total return         | 123%       | 390%           |
| Annual return (CAGR) | 6.4%       | 13.1%          |
| Annual volatility    | 9.1%       | 17.2%          |
| Sharpe ratio         | 0.51       | 0.69           |
| Worst drawdown       | -12.1%     | -33.7%         |
| Time in market       | 15%        | 100%           |
| Trades per year      | 49         | 0              |

## Sensitivity

Same period at a 0.50 threshold (5 bps):

|                      | Strategy   | Buy and hold   |
|:---------------------|:-----------|:---------------|
| Total return         | 256%       | 390%           |
| Annual return (CAGR) | 10.3%      | 13.1%          |
| Annual volatility    | 16.3%      | 17.2%          |
| Sharpe ratio         | 0.57       | 0.69           |
| Worst drawdown       | -33.7%     | -33.7%         |
| Time in market       | 83%        | 100%           |
| Trades per year      | 48         | 0              |

Same period at 0.57 with zero trading costs:

|                      | Strategy   | Buy and hold   |
|:---------------------|:-----------|:---------------|
| Total return         | 205%       | 390%           |
| Annual return (CAGR) | 9.0%       | 13.1%          |
| Annual volatility    | 9.1%       | 17.2%          |
| Sharpe ratio         | 0.78       | 0.69           |
| Worst drawdown       | -11.7%     | -33.7%         |
| Time in market       | 15%        | 100%           |
| Trades per year      | 49         | 0              |

Daily equity curves are in `reports/equity_curve.csv`.
