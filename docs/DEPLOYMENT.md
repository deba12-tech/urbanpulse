# Deployment plan (publication gate)

## Recommended architecture
The existing Streamlit app serves Plotly charts from **read-only, prepared parquet/CSV/GeoJSON and report files**. It does not need FastAPI, a database or a GPU and should not collect or train during app startup. The separate offline Python pipeline creates the snapshot. Source observations, credentials, local paths, virtual environments and raw/processed directories are excluded from the public code repository and Docker build context.

### Containerized deployment: recommended for a private research demo
The Dockerfile uses supported Python 3.13 and pins the dashboard runtime, runs unprivileged, exposes port 8501 and has a Streamlit health check. Docker Compose binds only to loopback and mounts the existing processed-data directory read-only. With Docker Desktop/Engine running, execute from repository root:

```powershell
docker compose config
docker compose up --build
```

Visit http://127.0.0.1:8503. Stop with Ctrl+C or `docker compose down`. To deploy to a private host, transfer an authorized processed snapshot separately into a volume (never embed raw data in an image or commit it). Mount at /data/processed and bind to a managed host port; use TLS and authenticated access if the audience is restricted. No framework or site secrets are required for local execution. Never disable CORS/XSRF just to work around hosting. Docker setup docs: https://docs.streamlit.io/deploy/tutorials/docker.

### Streamlit Community Cloud: public results edition; full data access requires permission
[Community Cloud deployment docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). Connect GitHub, select the repository and main branch, entrypoint `app/main.py`, Python 3.13 (supported runtime), then deploy. `app/requirements.txt` contains runtime-only dependencies. Community Cloud runs on a separate Linux machine and cannot access your local ignored data. Provide a permitted, versioned data snapshot separately before expecting the full interactive demo: if source licenses permit distribution, explicitly approve the derived data storage approach (repository, authorized object store, or another host with mounted private data). Do not force-add data directories or publish raw measurements. The code-only app automatically renders a clearly labelled public research-results edition using the already committed aggregate reports and archived screenshots. The eight research areas remain accessible; city, indicator and model-evaluation selectors are live, but record-level, date-range, path and station/road geometry interactions require the full authorized snapshot. An explicit invalid URBANPULSE_DATA_DIR still shows setup instructions rather than masking a configuration mistake. The owner can preview the report-only edition locally with URBANPULSE_PUBLIC_RESULTS=1. No raw or processed record tables are added to the public repository.

### Full hosted dashboard with private snapshot

The original full-data application can use a private GitHub repository containing only a prepared snapshot archive named `snapshot.zip`. The data repository must remain private; do not upload raw source files, credentials or the Python environment. Use an authorized research snapshot and retain provider attribution and usage limitations. In Settings > Secrets on Streamlit Cloud, configure the four values below. Use a fine-grained GitHub token restricted to the private snapshot repository with Contents: Read-only. Never paste that token into Git, the README, logs or chat.

```toml
URBANPULSE_SNAPSHOT_REPO = "OWNER/PRIVATE_DATA_REPO"
URBANPULSE_SNAPSHOT_REF = "main"
URBANPULSE_SNAPSHOT_SHA256 = "SHA-256 of the prepared snapshot.zip"
URBANPULSE_SNAPSHOT_TOKEN = "<read-only token entered directly in Streamlit Secrets>"
```

The dashboard downloads the archive server-side, verifies the expected hash, validates exactly the expected processed-file names and extracts to a temporary server-only directory. It does not serve the archive as a downloadable file. Neither training nor acquisition logic changes, and local files take precedence. A failed or unavailable private snapshot is explicitly reported; the already published aggregate mode remains available. Revoke or rotate the least-privilege token when required and update only Streamlit Secrets. The app visualizes observations for research, not official or regulatory use.

## Environment variables
| Variable | Required? | Example and meaning |
|---|---|---|
| URBANPULSE_DATA_DIR | Optional | Absolute path to prepared output; default repository data/processed. Dashboard reads only. |
| STREAMLIT_SERVER_ADDRESS / STREAMLIT_SERVER_PORT | Optional | Standard host/port configuration; local defaults in launch script. |

Do not add API keys to source or tracked configuration. The verified pipeline uses public WBPCB, IMD rainfall, OpenAQ archive and OSM download interfaces without credentials. If future authorized API credentials are needed, put them in environment variables or host secret manager, not URLs committed to provenance.

## Data license and launch gate
WBPCB's sensor network page limits its purpose to research/broad pollution trends rather than regulatory use. No affirmative redistribution license for its sensor export or IMD gridded files was established during this audit; OpenAQ users must check the original source terms and attribute OpenAQ, while OSM has ODbL obligations. The code repository includes only research summaries, figures, provenance and documentation, not raw or full processed files. Review source permissions before uploading a data-bearing demo to a public host. Keep public figures clearly attributed. The project is not an official city AQI, traffic service or health advisory.

## Verification
The local Python app is tested separately from the Docker configuration. Run `python -m src.data.audit` and `python -m pytest -q` before building. Docker daemon must be running before image build/health can be tested; review the release report for the exact checks performed.

The original research run and exact Windows lock use Python 3.10.0; keep that historical environment for result reproduction, not a public server. Python 3.10 is outside its normal security-support window by the release date. See https://devguide.python.org/versions/.
