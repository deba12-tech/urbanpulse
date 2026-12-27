# UrbanPulse AI — Urban Intelligence & Prediction Platform

**Siliguri · Malda · Kolkata**

End-to-end data science: verified WBPCB historical hourly sensor records, IMD gridded rainfall, separate OpenAQ/CPCB reference-monitor observations, OpenStreetMap roads, transparent quality checks, statistical analysis, time-aware forecasts and an eight-section Streamlit interface.

## Reproduce locally (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m src.data.collect
.\.venv\Scripts\python.exe -m src.data.prepare
.\.venv\Scripts\python.exe -m src.features.analysis
.\.venv\Scripts\python.exe -m src.geospatial.roads
.\.venv\Scripts\python.exe -m src.models.forecast
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app/main.py
```

On macOS/Linux replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`; use requirements.txt if the Windows lock includes platform-specific dependencies. Initial research window: January 2023 to December 25, 2026. Raw data cached by source/city/station. Collection is idempotent; only rerun what is needed. `--sources wbpcb imd openaq osm` and `--start YYYY-MM-DD --end YYYY-MM-DD` configure ingestion. Public services can rate-limit requests.

## Structure
- data/raw/ — immutable source files and provenance sidecars
- data/processed/ — normalized observations, quality, aggregates, forecasts, metrics
- src/data/ — ingestion and cleaning
- src/features/ — statistics, clustering and anomaly detection
- src/models/ — chronological forecast evaluation
- src/geospatial/ — measured station coordinates and mapped road geometry
- app/ — Streamlit/Plotly interface
- notebooks/ — EDA walkthrough
- tests/ — data and leakage tests
- docs/ — methodology, source registry, evaluation

Generated datasets are gitignored; reproduce from the source collector or retain the local data folder. Do not publish raw third-party datasets without reviewing applicable terms.

## Scientific limitations
WBPCB sensors are for research, not regulatory city AQI. The city statistic is median across available station-hours, then daily mean. Changing station coverage can influence results. IMD rainfall is a nearest-grid estimate, not a city rain gauge. OpenAQ reference observations are kept separate, and missing values cannot be inferred from other cities. No verified traffic volume/speed measurements, so mapped road density is not traffic. Forecasts are model estimates, not a health advisory. No fabricated production measurements.

See [data sources](docs/DATA_SOURCES.md), [methodology](docs/METHODOLOGY.md), [evaluation](docs/MODEL_EVALUATION.md). Attribution: WBPCB, CPCB/OpenAQ, IMD (Rajeevan et al. 2008), © OpenStreetMap contributors (ODbL). Academic portfolio project, not affiliated with government agencies.
