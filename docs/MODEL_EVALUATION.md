# Model evaluation — verified run

A chronological 70/15/15 split with rolling-origin forecasts was applied to 2023–2026 observations. The models selected on validation MAE were independently evaluated on holdout origins. All four hourly models and six daily models completed for every city.

| City | Horizon | Validation-selected model | Holdout MAE | RMSE | R² | Observed comparisons |
|---|---|---|---:|---:|---:|---:|
| Kolkata | 24 h | Linear Regression | 11.51 | 16.78 | 0.649 | 288 |
| Malda | 24 h | XGBoost | 9.76 | 15.32 | 0.607 | 288 |
| Siliguri | 24 h | XGBoost | 8.50 | 14.58 | 0.519 | 288 |
| Kolkata | 7 d | Linear Regression | 13.58 | 16.73 | 0.474 | 84 |
| Malda | 7 d | Prophet | 21.84 | 26.18 | -0.675 | 84 |
| Siliguri | 7 d | Persistence | 10.32 | 13.26 | -0.219 | 84 |

## Interpretation
The 24-hour models showed positive holdout R² for the three city study series. Malda and Siliguri seven-day forecasts had negative R² in the later holdout, indicating weaker generalization than a constant holdout-mean benchmark. The validation-selected persistence model for Siliguri is an honest baseline. Longer range forecasts are exploratory rather than decision-grade. Negative R² is intentionally retained rather than hidden or tuned using holdout data.

All comparisons, including persistence and non-selected models, are in data/processed/model_metrics.csv. All observed-vs-predicted pairs are in backtest_predictions.parquet. Forecasts, empirical residual bands, and source dates are in forecasts.parquet. No target values were fabricated.