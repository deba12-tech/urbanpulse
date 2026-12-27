# Model card — UrbanPulse AI AQI study forecasts

## Intended use
Educational forecasting benchmark for three selected urban monitoring networks in West Bengal. Not official CPCB AQI, medical/health advice, emergency warnings, or decisions about public exposure.

## Data and target
WBPCB sensor network, 278,419 cleaned station-hour observations, 1 Jan 2023–25 Dec 2026. The hourly target is a median across available selected sensors per city. The daily target averages hourly medians if at least 18 hours are populated. Reference OpenAQ measurements and IMD grids remain separate; they are not injected as future exogenous features.

## Candidate models and training
Persistence, Linear Regression, Random Forest, XGBoost (hourly and daily); ARIMA and Prophet (daily). Lag features: hourly 1, 2, 3, 6, 12, 24, 48, 168; daily 1, 2, 3, 7, 14, 28. Rolling historical mean windows hourly 3,12,24,168 and daily 3,7,14,28. Cyclical hour/day-of-week/day-of-year calendar features. Train-only median imputation and scaling (where used). Forecast values clipped to 0–500, missing true targets excluded from metrics. ARIMA filters known observations using fixed fitted parameters, and Prophet uses its fitted historical trend/calendar seasonality. Training code is authoritative; no fitted pickle is published or loaded by the dashboard.

## Evaluation
70/15/15 chronological series segments, 12 origins each in validation and holdout. Candidate selection by validation MAE, refit using train+validation for independent holdout. Later actuals may be included only as observations already known at a later origin, never as within-horizon future features. Refit selected model on all observations for 93 future points. See [actual metrics](../reports/verified-run/model_metrics.csv) and [evaluation](MODEL_EVALUATION.md).

Hourly validation-selected MAE range 8.50–11.51, positive R² but not uniformly better than persistence. Seven-day results are materially weaker; negative R² for Malda and Siliguri, Kolkata and Malda lose to persistence on MAE. Positive R² does not imply decision-grade performance. Validation-residual bands are empirical, not calibrated coverage guarantees.

## Risks and known limitations
Changes in instrument/station coverage, seasonality, unmodeled exogenous weather, missing observations, sensor biases, incomplete geographic coverage and regime shift. Source AQI aggregate is not official CPCB AQI. Pooled horizon metrics conceal horizon-specific error, 12 rolling origins are limited, and there is no separate later external validation. Results not peer reviewed. No inference of individual health, traffic flows or cause of pollution.

## Reproduction and monitoring
`python -m src.models.forecast --strict` regenerates results. `python -m src.data.audit` verifies actual-target joins, split boundaries, selected models and all stored metric calculations. Preserve the original evaluation split. New model development should define new validation/holdout windows or independently reserved future measurements before comparing improvements. The dashboard only reads prepared estimates; it does not retrain behind user requests.
