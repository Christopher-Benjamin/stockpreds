# Model comparison (walk-forward backtest)

Data through 2026-12-08. Backtest from 2002-01-01, retraining every 250 trading days on all earlier data.

- **AUC**: 0.5 = no skill, threshold-free.
- **Base rate**: share of days the market actually went up, i.e. the precision of always predicting "up". **Edge** = precision minus base rate.
- **Test** columns: threshold chosen on 2002-01-01–2014-01-01 (best precision with at least 10% of days called), then applied to 2014-01-01 onward.
- **Test z**: test edge divided by its standard error if the model had no skill. Around 2 or more is worth a second look; below that it is indistinguishable from luck.
- 5-day targets overlap from day to day, so their results are noisier than they look.

| Model                | Features   | Target   |   AUC | Base rate   | Precision @0.5   | Edge @0.5   | Up calls @0.5   |   Test thr. | Test base   | Test precision   | Test edge   | Test up calls   |   Test z |
|:---------------------|:-----------|:---------|------:|:------------|:-----------------|:------------|:----------------|------------:|:------------|:-----------------|:------------|:----------------|---------:|
| Original notebook RF | original   | 1-day    | 0.5   | 54.1%       | 54.0%            | -0.1%       | 3149/6273       |        0.54 | 54.1%       | 52.7%            | -1.3%       | 941/3252        |     -0.8 |
| Logistic             | new        | 1-day    | 0.524 | 54.1%       | 55.1%            | 1.1%        | 4582/6273       |        0.62 | 54.1%       | 53.4%            | -0.6%       | 131/3252        |     -0.1 |
| Random forest        | new        | 1-day    | 0.522 | 54.1%       | 54.8%            | 0.7%        | 4738/6273       |        0.57 | 54.1%       | 58.4%            | 4.4%        | 493/3252        |      1.9 |
| Gradient boosting    | new        | 1-day    | 0.521 | 54.1%       | 55.2%            | 1.1%        | 3931/6273       |        0.62 | 54.1%       | 56.0%            | 2.0%        | 332/3252        |      0.7 |
| Logistic             | new        | 5-day    | 0.508 | 57.8%       | 57.8%            | -0.0%       | 5240/6269       |        0.57 | 59.9%       | 61.4%            | 1.4%        | 1819/3248       |      1.3 |
| Random forest        | new        | 5-day    | 0.518 | 57.8%       | 58.5%            | 0.7%        | 5303/6269       |        0.57 | 59.9%       | 60.7%            | 0.8%        | 1821/3248       |      0.7 |
| Gradient boosting    | new        | 5-day    | 0.524 | 57.8%       | 59.4%            | 1.5%        | 4508/6269       |        0.69 | 59.9%       | 59.5%            | -0.4%       | 440/3248        |     -0.2 |

Original RF at the notebook's 0.60 threshold: precision 49.9% on 475 calls vs base rate 54.1%.
