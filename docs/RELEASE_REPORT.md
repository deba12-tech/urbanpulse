# UrbanPulse AI — Publication-readiness report
**Release review: 27 December 2026** · Original implementation commit **3833b20** · Independently reproduced release-candidate commit **5c548d9**; final code commit **6857971** was independently validated with the regenerated snapshot, frozen-reference audit and the full supported-runtime test suite.

## Decision
**GitHub:** Ready for a code-only research portfolio publication with attributed aggregate findings, charts, source references and screenshots. Raw and full processed datasets, local environments and credentials are excluded. No remote has been created or pushed.

**Deployment:** The app's supported Python 3.13 runtime is verified end-to-end locally and the Docker/Compose configuration is prepared and parses. A data-bearing public deployment is not yet approved/complete: WBPCB/IMD redistribution permission and an authorized remote processed-data snapshot need resolution. Docker daemon was not running on the verification computer, so container image build and health were not verified. A code-only checkout intentionally displays a setup state.

## What changed
- Preserved the original project and history. Replaced the short README with an evidence-driven research writeup, exact benchmark results, sections on data sources, why the three cities, preprocessing, EDA, chronology, limitations, screens, architecture, installation, and deployment.
- Added five figures generated directly from actual processed data and three actual dashboard screenshots. Added an evaluation notebook and stable notebook cell IDs.
- Independently audited every source checksum, all model score calculations, observed target joins, validation-only selection, and chronological holdout boundaries. Added repeatable integrity and frozen-benchmark comparison commands, source-cache checksum enforcement, and a strict incomplete-model-run exit option. Training features, model hyperparameters, cutoffs, selection and forecast evaluation methodology are unchanged.
- Two explicitly documented non-ML credibility fixes: separate neutral marker for stations with missing observed AQI; city circular wind direction uses only stations with positive measured wind speed. AQI and all model inputs/results are unchanged.
- Pinned research dependencies, added separate lean dashboard dependencies, a supported Python 3.13 container configuration, read-only data mount, local health check, optional data-path environment variable, and a minimal-permission code-only CI workflow.
- Expanded ignore rules for local data, environments, credentials, caches and logs; retained essential local data and prior work. Removed obsolete screenshot duplicates after preserving fresh publication screenshots. No data fabrication, model replacement, force-push or repository publication.

## Verification results

| Check | Result |
|---|---|
| Original 7 tests | Preserved and passed |
| Expanded suite, with original real data | **11 passed** |
| Clean clone with no data | **9 passed, 2 data-dependent skips**; explicit setup state verified |
| Clean clone with original archived source cache | Fresh isolated Python 3.10.0 / exact lock; dependency check passed; preparation, statistics, geospatial, six forecast experiments rerun |
| Source hashes | **126 verified; 0 mismatches** |
| Observations | 278,419 cleaned station-hour rows; 58,500 separately sourced reference rows |
| Backtest integrity | 9,936 stored observed-vs-predicted pairs matched processed observations; 60 metric rows independently recalculated |
| Reproduction | Eight complete output tables matched to numerical tolerance, including all 93 forecast steps |
| Original comparison | All six validation-selected models identical; max absolute metric differences: MAE 5.33e−15, RMSE 1.42e−14, R² 1.98e−16 |
| Notebooks | Both notebook code-cell sequences executed with real data in the clean research environment |
| Supported serving | Python 3.13.7, only app runtime dependencies installed, dependency check passed; all eight pages and Malda 7-day selection passed; actual desktop/mobile browser HTTP 200 with no app exception |
| Supported research pins | Python 3.13.7 full pinned root dependencies installed, dependency check passed; 9 targeted tests and the final full 11-test suite passed using regenerated data. Full benchmark reproduced using the historical 3.10 lock. |
| Deployment configuration | Docker Compose config parsed; image/runtime container build not run because Docker engine was stopped |
| Publication security | Staged tracked files and all prior Git commits scanned for common token/key patterns, private home paths, credential-bearing source URLs and sensitive file paths: zero flags. Relative Markdown links checked. Heuristic audit, not a guarantee. |
| Public deployment / GitHub CI | Not performed; workflow prepared and code tests run locally |

Machine-readable evidence: [integrity audit](../reports/verified-run/integrity_audit.json), [release verification](../reports/verified-run/release_verification.json), [model results](../reports/verified-run/model_metrics.csv), [source manifest](../reports/verified-run/source_manifest.json). Exact reproduction uses the original archive, not a fresh download from services that can revise data.

## Research verdict
The selected hourly models achieve MAE 8.50–11.51 study-AQI points, but only two of three beat persistence. Seven-day results are materially weaker: Malda and Siliguri have negative holdout R²; Kolkata and Malda lose to persistence on MAE. The original selection stays fixed. No causal, regulatory, health, traffic or uniformly high-performance claim is supported. The 278,419 station-hour observations and 58,500 individual reference measurements remain separate datasets.

## Remaining issues / release gates
1. Data-bearing public host requires source-term review and an authorized processed-data snapshot; no raw data should be uploaded or force-added. No source redistribution license has been presumed.
2. Docker engine was not running, so build the configured container and verify health on a Docker-enabled machine before deploying it. The supported Python runtime and actual browser app are already tested locally.
3. GitHub CI is configured but not run on GitHub until pushed. Remote Linux differences and a public host remain untested.
4. Missing Malda reference CO/O₃, incomplete wind/gas coverage, missing 2026 IMD grid rainfall, and no verified traffic counts/speeds are explicitly disclosed.
5. Longer-horizon generalization needs improved features and a later independent evaluation period. No new metrics were fabricated or tuned on the existing holdout.
6. Project owner may choose a code license separately; no third-party license is assumed. Code/results/figures publication is distinct from redistribution of underlying data.

## Exact GitHub publication steps
Create a new **empty** repository named `urbanpulse-ai` on GitHub (do not initialize it with a README, license, or .gitignore). Choose your intended visibility. Then run these PowerShell commands from the UrbanPulse project folder:

```powershell
git status --short
git branch --show-current
git remote -v
git remote add origin (Read-Host "Paste your new empty GitHub repository HTTPS URL")
git push -u origin main
```

Use the HTTPS clone URL GitHub shows. Complete Git Credential Manager/GitHub authentication if prompted. If an origin already exists, inspect it rather than adding or replacing it blindly. Never use git add -f on data directories; the published source tree excludes raw/processed data and private settings.

To test private container deployment after installing/starting Docker:
```powershell
docker compose config
docker compose up --build
```
Open http://127.0.0.1:8503. For the public Streamlit Cloud path, connect the approved GitHub repository, branch main, app/main.py, Python 3.13, and provide approved data separately. See [deployment](DEPLOYMENT.md).

## File-level changes
The following paths were added or modified relative to the original implementation commit. All essential existing source modules, data and prior commits were retained.

| Status | File |
|---|---|
| Added | `.dockerignore` |
| Added | `.env.example` |
| Added | `.github/workflows/checks.yml` |
| Modified | `.gitignore` |
| Added | `Dockerfile` |
| Added | `NOTICE.md` |
| Modified | `README.md` |
| Modified | `app/main.py` |
| Added | `app/requirements.txt` |
| Added | `compose.yaml` |
| Added | `docs/DEPLOYMENT.md` |
| Modified | `docs/METHODOLOGY.md` |
| Added | `docs/MODEL_CARD.md` |
| Added | `docs/RELEASE_REPORT.md` |
| Added | `docs/REPRODUCIBILITY.md` |
| Added | `docs/assets/architecture.svg` |
| Added | `docs/assets/dashboard_geospatial.png` |
| Added | `docs/assets/dashboard_overview.png` |
| Added | `docs/assets/dashboard_prediction.png` |
| Added | `docs/assets/forecast_example.png` |
| Added | `docs/assets/holdout_mae.png` |
| Added | `docs/assets/seasonal_aqi.png` |
| Added | `docs/assets/station_coverage.png` |
| Modified | `notebooks/01_environmental_eda.ipynb` |
| Added | `notebooks/02_forecast_evaluation.ipynb` |
| Modified | `reports/verified-run/README.md` |
| Added | `reports/verified-run/integrity_audit.json` |
| Added | `reports/verified-run/release_verification.json` |
| Added | `requirements-notebooks.txt` |
| Modified | `requirements.txt` |
| Added | `src/data/audit.py` |
| Modified | `src/data/collect.py` |
| Modified | `src/data/prepare.py` |
| Modified | `src/models/forecast.py` |
| Added | `src/visualization/release_figures.py` |
| Modified | `tests/test_forecast.py` |
| Modified | `tests/test_prepare.py` |
| Added | `tests/test_release_audit.py` |
