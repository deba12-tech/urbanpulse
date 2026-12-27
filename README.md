<h1 align="center">UrbanPulse</h1>
<p align="center"><strong>Urban Intelligence &amp; Forecasting Platform</strong><br>Siliguri · Malda · Kolkata | West Bengal, India</p>
<p align="center">A reproducible environmental data science study from real monitoring records to independently evaluated forecasts and an interactive research dashboard.</p>

![Actual UrbanPulse Field Atlas dashboard with geographic monitoring context and historical study data](docs/assets/dashboard_overview.png)

**Research snapshot:** 1 Jan 2023 – 25 Dec 2026 · 9 WBPCB stations · 278,419 cleaned station-hour records · 58,500 separate reference-monitor measurements · 6 city/horizon experiments · 8 dashboard sections.

[Dataset & provenance](#data-and-provenance) · [Methodology](#data-preparation) · [EDA](#exploratory-findings) · [Model evaluation](#forecasting-and-model-evaluation) · [Architecture](#architecture) · [Run locally](#run-locally) · [Deployment](#deployment) · [Limitations](#limitations)

> **Research use only.** The reported study AQI aggregates sensor readings from selected stations. It is not the official CPCB city AQI, an operational traffic forecast, or a health advisory. Historical measurements, derived estimates and model output are explicitly distinguished.

## Project overview & problem statement

Environmental data arrives from fragmented sources with different instruments, spatial resolutions, timestamps and missingness. UrbanPulse investigates whether a reproducible workflow can combine compatible observations, quantify coverage, compare environmental patterns within a region, and make useful short-horizon predictions without hiding forecast failure or fabricating missing information.

### Why these cities?

- **Siliguri:** a northern West Bengal urban centre and a useful perspective outside the state capital.
- **Malda:** a different district-town context, making the analysis meaningful beyond large metropolitan areas.
- **Kolkata:** a metropolitan comparison with a different urban form and monitoring network.

The design keeps the state context consistent while sampling contrasting urban settings. Three selected stations per city create a transparent, bounded study sample; they do not establish equal representativeness, population exposure or a causal comparison.

## Data and provenance

Each source response has a retrieval timestamp, URL, byte count and SHA-256 integrity record. Original data is retained locally by city/station where possible; geographic grids and road geometries retain source metadata. The tracked research outputs are aggregate results and provenance, not the underlying third-party observation files.

| Dataset | Verified coverage | Records / extent | Role |
|---|---|---:|---|
| [WBPCB historical hourly sensor network](https://aqmsdata.wbpcb.gov.in/hourly) | Jan 2023–Dec 2026; 3 stations per city | 278,453 raw; **278,419 cleaned** | Main AQI/PM time series, station weather measurements |
| [OpenAQ/CPCB archive](https://docs.openaq.org/aws/about) | Nov 2025, Siliguri & Kolkata | **58,500 separate measurement rows** | Reference-monitor pollutants and meteorology, original units |
| [IMD gridded rainfall](https://imdpune.gov.in/cmpg/Griddata/Rainfall_1_NetCDF.html) | 2023–2025, three nearest 1° grid cells | 3,288 city/grid-day values | Gauge-derived rainfall estimates, not city rain gauges |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Retrieved during the study run; three geographic windows | 16,792 mapped ways | Mapped roads and projected length/density; not traffic measurements |

The [data.gov.in CPCB catalog](https://data.gov.in/catalog/historical-daily-ambient-air-quality-data) and [IMD weather API](https://api.imd.gov.in/public/api_reference.html) were assessed. Older NAMP measurements were not integrated into the main time series; the IMD current-weather mapping endpoint returned HTTP 401. No incompatible datasets were joined or invented. See the [source inventory](docs/DATA_SOURCES.md), [manifest](reports/verified-run/source_manifest.json) and [NOTICE](NOTICE.md).

### Verified counts

| City | Raw WBPCB station-hours | Clean station-hours | Valid AQI hours | Separate OpenAQ reference rows |
|---|---:|---:|---:|---:|
| Siliguri | 96,681 | 96,669 | 96,669 | 29,512 |
| Malda | 83,849 | 83,841 | 83,828 | Not acquired |
| Kolkata | 97,923 | 97,909 | 97,909 | 28,988 |
| **Total** | **278,453** | **278,419** | **278,406** | **58,500** |

Reference rows are individual pollutant/sensor measurements, not independent station-hours; **do not add them to the cleaned WBPCB hourly count**. The main series produced 104,624 hourly city aggregates and 4,365 daily city rows.

![Coverage by nine stations, 81.0 to 98.9 percent of each station's own observation span](docs/assets/station_coverage.png)

## Data preparation

1. Fetch original public responses with documented endpoints and the station registry; retain raw files, source units, geographic coordinates and source time information.
2. Convert provider date/hour to an IST time grid, retain original UTC created/updated values, parse numeric values and reject invalid timestamps.
3. Remove **34 duplicated station-hour rows** using station ID plus hour, preferring the latest source update. Physically implausible fields are marked missing; plausible pollution extremes remain.
4. Audit **24,910 missing station-hours** within each station's own observed span and 13 missing/invalid AQI values in cleaned rows. PM2.5 and PM10 were populated in the cleaned sensor table; wind speed was missing in 172,854 rows.
5. Compute the median of available station readings for each city/hour; daily means require **at least 18 populated hours per variable**. Report station availability. No missing target observations are imputed for evaluation.
6. Keep reference monitoring separate to preserve instrument differences and original units. IMD rainfall uses nearest-cell extraction; no value is invented for an absent year or observational source.
7. Use lagged observations, rolling means and calendar cycles; model-specific imputation/scaling fits exclusively on chronological training observations.

Full field validation, transformation thresholds, and statistical caveats are in [METHODOLOGY](docs/METHODOLOGY.md).

## Exploratory findings

Daily study AQI means over the verified period: **Siliguri 69.03, Malda 81.03, Kolkata 85.87**. The seasonal comparison shows higher average study AQI in winter than monsoon across all three cities.

![Observed seasonal averages by city, showing higher winter than monsoon study AQI](docs/assets/seasonal_aqi.png)

- Winter means were 103.46 (Siliguri), 117.45 (Malda) and 144.38 (Kolkata), versus monsoon means of 41.14, 50.80 and 51.94.
- Exploratory Spearman association between daily study AQI and PM2.5 ranged from 0.972 to 0.981; rainfall associations were negative where aligned data existed. AQI is partly constructed from pollution concentrations, so this correlation is **not evidence of an independent causal relationship**.
- K-Means (4 clusters, training-fitted scaling), DBSCAN (descriptive retrospective density clusters), and Isolation Forest (training-fitted unusual-day detector) support exploratory pattern analysis. DBSCAN yielded one dense cluster per city plus noise; do not overinterpret the clusters or flagged events.
- OSM road density in matched geographic study windows was 12.34, 5.99 and 14.42 mapped km/km² for Siliguri, Malda and Kolkata, respectively. The metric reflects mapped roads and study boundaries, not observed speed, congestion, emissions or traffic counts.

See [verified statistical results](reports/verified-run/statistical_analysis.json), [seasonal summary](reports/verified-run/seasonal_summary.csv), [road metrics](reports/verified-run/road_metrics.csv) and [EDA notebook](notebooks/01_environmental_eda.ipynb). The Kruskal-Wallis result is exploratory because of temporal dependence and variable station coverage; no causal inference is claimed.

## Forecasting and model evaluation

**Targets:** 24-hour (hourly study AQI) and 7-day (daily study AQI). This is a six-way comparison: three cities × two horizons. Persistence, Linear Regression, Random Forest and XGBoost are evaluated at both horizons; ARIMA and Prophet are additionally evaluated on daily series. The pipeline uses actual observations up to the forecast origin and recursive predictions for later steps. Forecasts do not have access to future observed weather or future AQI.

### Chronological protocol

- Split each regularly indexed city series into approximately **70% train, 15% validation, 15% holdout** in time order; no shuffled splits.
- Train on the first segment; compare forecasts at 12 rolling origins within the validation segment. Select the model using validation MAE only.
- Refit each candidate on the train+validation segment and evaluate at 12 rolling origins in the subsequent independent holdout. At later rolling origins, past observations are legitimate available information; no future target is a feature.
- Forecast the full 24 or 7 steps at each origin, rather than evaluating only one-step predictions. For each model, metrics pool the observed target pairs. Holdout comparisons number 288 (hourly) or 84 (daily) per city/model.
- Calculate MAE (mean absolute error), RMSE (square root of mean squared error) and R² (variance-explanation score relative to the holdout mean). Select based on validation, **never on holdout results**.
- Finally refit the selected model using available historical observations to create 93 dated future output steps. The resulting prediction is an estimate, not a new observation.

Hourly train/validation cutoffs: 15 Oct 2025 11:00 and 21 May 2026 17:00 IST. Daily cutoffs: 14 Oct 2025 and 20 May 2026. All holdout targets lie after their respective validation cutoff and end by 25 Dec 2026.

### Actual independent holdout results

| City | Horizon | Validation-selected model | MAE ↓ | RMSE ↓ | R² ↑ | Persistence MAE ↓ |
|---|---|---|---:|---:|---:|---:|
| Siliguri | 24 h | XGBoost | **8.50** | 14.58 | 0.519 | 11.83 |
| Malda | 24 h | XGBoost | 9.76 | 15.32 | 0.607 | 10.24 |
| Kolkata | 24 h | Linear Regression | 11.51 | 16.78 | 0.649 | **10.11** |
| Siliguri | 7 d | Persistence | 10.32 | 13.26 | **−0.219** | 10.32 |
| Malda | 7 d | Prophet | 21.84 | 26.18 | **−0.675** | **10.73** |
| Kolkata | 7 d | Linear Regression | 13.58 | 16.73 | 0.474 | **10.41** |

All scores are from the existing verified run. Bold is emphasis, not model selection by holdout. The selected 24-hour models have positive holdout R²; Siliguri and Malda improve on persistence in MAE while Kolkata does not. The seven-day selected models are weak: Kolkata and Malda underperform persistence, Siliguri selects persistence itself, and two selected models have negative R². **No claim of uniformly superior performance is made.** An exogenous-weather forecast protocol, improved seasonal baselines and a later untouched external evaluation period are appropriate next steps—not retuning against the existing holdout.

![Six-panel holdout MAE comparison with validation-selected models explicitly marked](docs/assets/holdout_mae.png)

![First Siliguri holdout origin actual versus XGBoost predicted 24-hour path; illustrative, not an aggregate score](docs/assets/forecast_example.png)

Full results: [all 60 metric rows](reports/verified-run/model_metrics.csv) · [forecast metadata](reports/verified-run/forecast_metadata.json) · [model evaluation](docs/MODEL_EVALUATION.md) · [model card](docs/MODEL_CARD.md) · [evaluation notebook](notebooks/02_forecast_evaluation.ipynb). Validation-residual bands in the app are empirical 10th–90th percentile residual summaries, **not calibrated probabilistic guarantees**.

### Research integrity checks

The independent release audit verified every one of the **126 acquired source SHA-256 checksums**, tied all **9,936 backtest pairs** to actual processed observations, recalculated all **60 metric rows** to floating-point precision, confirmed all six time splits and validation-only model selections, and checked all 93 future-step labels. See [integrity audit](reports/verified-run/integrity_audit.json) and the reproducible `python -m src.data.audit` command. Synthetic values exist only in isolated small automated test fixtures, not production datasets.

## Dashboard

The Environmental Field Atlas interface gives maps and analytical evidence priority through an editorial visual system, clear forecast/observation boundaries, station-focused exploration and responsive metric registers. See the [dashboard design gallery and verification](docs/DASHBOARD_DESIGN.md) for all eight screens, focused station and responsive views. The research data and model results are unchanged.

| View | Research functionality |
|---|---|
| Overview | Historical city metrics, trajectories, city comparison and station map |
| Air Quality Intelligence | AQI, PM2.5/PM10, hourly/daily filters, reference pollutants where available |
| Weather Intelligence | Temperature, humidity, verified wind, gridded rainfall and correlation |
| Traffic Intelligence | Measured mapped road geometry/density as infrastructure; missing real traffic explicitly disclosed |
| Predictive Analytics | Validation and holdout model metrics, forecast path, rolling-origin actual vs predicted, clusters/anomalies |
| Geospatial Explorer | Verified station coordinates and optional road geometry overlay |
| City Comparison | Same-date comparisons, seasonality and coverage |
| Data Sources & Methodology | Provenance, quality report, documentation, downloadable manifest |

Full local preview: start the app and open http://127.0.0.1:8502. The screenshots below were captured from the actual full-data application. The same full-data research dashboard is available on the hosted link in Deployment.

![Actual forecast laboratory with Siliguri holdout metrics and empirical residual band](docs/assets/dashboard_prediction.png)

![Actual geographic field atlas with selected-date monitoring locations and mapped road overlay](docs/assets/dashboard_geospatial.png)

## Architecture

![Offline data acquisition, validation, exploratory and predictive analysis, snapshot, and read-only Streamlit runtime](docs/assets/architecture.svg)

```mermaid
flowchart LR
    A[WBPCB / IMD / OpenAQ / OSM] --> B[Raw acquisition + SHA-256]
    B --> C[Clean station-hour records + quality audit]
    C --> D[City aggregates and reference tables]
    D --> E[Statistics + clustering + anomaly detection]
    D --> F[Chronological recursive forecasting]
    A --> G[OSM / GeoPandas spatial processing]
    E --> H[Processed snapshot]
    F --> H
    G --> H
    H --> I[Streamlit / Plotly read-only dashboard]
```

**Stack:** Python · Pandas · NumPy · SciPy · Matplotlib · Seaborn · Scikit-learn · XGBoost · Statsmodels · Prophet · GeoPandas · Shapely · Plotly · Streamlit · PyArrow · pytest.

```text
UrbanPulse/
├── app/                      # Streamlit, lean serving dependencies
├── src/
│   ├── data/                 # acquisition, validation, integrity audit
│   ├── features/             # EDA statistics, clustering, anomalies
│   ├── models/               # chronological model comparison
│   ├── geospatial/           # mapped road processing
│   └── visualization/        # reproducible publication figures
├── notebooks/                # EDA and forecast evaluation
├── docs/                     # sources, methodology, model card, deployment
│   └── assets/               # measured charts and actual screenshots
├── data/                     # local raw and prepared data (ignored)
├── reports/verified-run/     # aggregate release metrics and provenance
├── tests/                    # unit, integrity and dashboard checks
├── .github/workflows/        # code-only CI (runs after push)
├── Dockerfile / compose.yaml # read-only runtime data mount
└── requirements*.txt        # research lock, pinned runtime and notebooks
```

## Run locally

The original verified experiment used Python 3.10.0 with the pinned historical Windows lock. Use the same versions for a strict historical reproduction. Python 3.13 is the supported deployment target and the pinned research dependencies and targeted unit tests also passed on Python 3.13.7; do not use the old interpreter for public serving. An exact historical model reproduction was performed in the 3.10 lock.

### Reproduce the research pipeline (Windows PowerShell)

Run from the cloned repository root. A pre-existing authorized raw snapshot can be restored to `data/raw/` instead of downloading again. The collector caches verified responses, but online sources can change, so exact reproduction uses the original hash-verified raw snapshot.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

# Download only if the source snapshot is not present:
.\.venv\Scripts\python.exe -m src.data.collect --start 2023-01-01 --end 2026-12-25
.\.venv\Scripts\python.exe -m src.data.prepare
.\.venv\Scripts\python.exe -m src.features.analysis
.\.venv\Scripts\python.exe -m src.geospatial.roads
.\.venv\Scripts\python.exe -m src.models.forecast --strict
.\.venv\Scripts\python.exe -m src.data.audit
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.visualization.release_figures
```

For a new supported research setup use Python 3.13 and install the pinned top-level requirements.txt; historical scores were independently regenerated with the exact 3.10 lock. On other operating systems use `python -m venv .venv` and `.venv/bin/python`; install pinned top-level `requirements.txt` rather than the historical Windows-specific lock if platform differences require it. See [reproducibility notes](docs/REPRODUCIBILITY.md). The Git repository intentionally does not include raw/processed data. A code-only checkout displays the verified public research-results edition; full-data-dependent tests skip rather than substitute simulated values. Source availability may change; respect provider rate limits.

### Serve the dashboard (Python 3.13)

```powershell
py -3.13 -m venv .venv-app
.\.venv-app\Scripts\python.exe -m pip install -r app/requirements.txt
.\.venv-app\Scripts\python.exe -m streamlit run app/main.py --server.address 127.0.0.1 --server.port 8502
```

Optional: set `URBANPULSE_DATA_DIR` to the absolute location of an authorized prepared snapshot. On a machine with the historical full venv already installed, `./run.ps1` still launches the same local app. To open notebooks: install `requirements-notebooks.txt` into a research environment and launch `jupyter lab notebooks`.

## Deployment

**Live research dashboard:** [Open UrbanPulse on Streamlit](https://urbanpulse-nmjxwfgkav4dvdjtf4nyke.streamlit.app/). The hosted app uses the same verified prepared snapshot and eight interactive workspaces as the full local dashboard: city and historical date filters, station and road maps, observation charts, forecast paths, independent model comparisons and anomaly analysis. The processed archive is stored separately in private, read-only hosting storage rather than the public Git repository; aggregate reports remain an explicitly labelled fallback if snapshot access is unavailable. No mock data or operational monitoring claims.

Streamlit is the natural fit: no separate backend is required. The app reads prepared results; no expensive training occurs at startup. A Python 3.13 Dockerfile, Compose configuration, lean runtime pins, and optional read-only snapshot mount are prepared. For a local/private container demo, run `docker compose up --build` from a repository containing authorized prepared data. Visit http://127.0.0.1:8503.

For Streamlit Community Cloud, configure **main / app/main.py / Python 3.13**. The public aggregate fallback runs from the repository alone; the full hosted app uses privately configured snapshot access. The code repository alone intentionally will not carry raw or full processed data. See [deployment instructions and data-publication gate](docs/DEPLOYMENT.md) and [release report](docs/RELEASE_REPORT.md). The live dashboard is an archived research presentation, not a production monitoring service.

## Limitations

- Three selected WBPCB sensor sites per city; no area-wide exposure estimate, municipal-boundary coverage guarantee, regulatory AQI, or unbiased city representativeness.
- Different station uptime, changing station mix, missing gases/wind and unresolved WBPCB gas concentration units. No Malda CO/O₃ reference sample; no fabricated values.
- OpenAQ reference sample only November 2025 for two cities. IMD rainfall nearest 1° grid, through 2025 only.
- OSM roads are mapped infrastructure. Verified traffic count/speed data was not acquired.
- Models use AQI history and calendar, not future weather. Seven-day generalisation is weak; no health or regulatory decisions should rely on it.
- 12 origins per split and one historical holdout temporal regime; temporal dependence, source quality and distribution shift limit generalisation of metrics.
- Source terms and derived-data redistribution rights must be reviewed before a public data-bearing deployment.

## Attribution

[WBPCB](https://www.wbpcb.gov.in/) / [CPCB](https://cpcb.nic.in/) via [OpenAQ](https://openaq.org/); [IMD](https://imdpune.gov.in/cmpg/Griddata/Rainfall_1_NetCDF.html), Rajeevan, Bhate & Jaswal (2008), DOI: 10.1029/2008GL035143; © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL) / CARTO basemap. See [source notice](NOTICE.md). Independent academic portfolio research; no affiliation or regulatory endorsement.
