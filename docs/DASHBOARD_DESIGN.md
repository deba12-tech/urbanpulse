# UrbanPulse AI — Environmental Field Atlas

A design-led presentation refresh of the existing research application, with its eight sections, source snapshot, models, calculations and conclusions preserved.

## Visual system

- **Identity:** an original field-grid and pulse SVG monogram, numbered workspace navigation, date and city context line. No emoji icon system or decorative illustrations.
- **Palette:** warm paper `#f4f4ed`, chart paper `#fcfcf7`, light sage rail `#e8ebe3`, charcoal ink `#202a24`, forest `#275c45`, rust `#a64d34`, slate `#496675`. City colors consistently identify the three cities. The only gradient is the continuous study-AQI map scale; it encodes a measured statistic.
- **Type and hierarchy:** deliberate sans-serif hierarchy, compact monospaced metadata, tabular-number metric registers, editorial section rules and descriptions. Flat surfaces replace repetitive rounded cards.
- **Chart system:** consistent axes, units, legible legends, explicit hover labels, honest missingness, chart-only regular indices for showing gaps (no fabricated measurement), fixed city colors and clear baseline/validation-selection distinction.
- **Geospatial:** original OSM road geometry and verified station coordinates, interactive map pan/zoom, continuous study-AQI legend, neutral missing values and a selectable focused station with its actual geographic coordinates and valid AQI coverage.
- **Responsive:** desktop split compositions, stacked tablet/phone panels, compact 2×2 mobile metric register, keyboard-focus affordances, native city/date and horizon controls, explicit loading and empty states.

## Eight distinct workspaces

| Page | Composition |
|---|---|
| Overview | Map-first monitoring desk, selected-range KPI register, station list and historical comparison below. |
| Air quality | Primary observed series, indicator/resolution controls, station comparisons and separate reference data. |
| Weather | Temperature/humidity small multiples, rainfall bars, wind observations and annotated correlation heatmap. |
| Traffic | Road atlas with measured geometry, infrastructure statistics and strong traffic-data limitation. |
| Predictive | Forecast-origin boundary, empirical band, validation-selected scores, holdout comparison, origin inspection and flagged anomaly timeline. |
| Geospatial | Large map, selected-station focus and full station evidence table. |
| City comparison | Aligned historical series, city-colored flat metric register, seasonal distributions and data coverage. |
| Data sources | Station coverage bars with precise values, full quality table, actual provenance and documentation downloads. |

## Screenshots from the actual application

### Regional overview and focus

![Field Atlas monitoring network](assets/dashboard_overview.png)
![Selected station state with real coordinate focus](assets/dashboard_station_focus.png)

### Atmospheric, weather and infrastructure

![Air quality observations](assets/dashboard_air.png)
![Weather small multiples](assets/dashboard_weather.png)
![Mapped road infrastructure](assets/dashboard_traffic.png)

### Forecast evaluation and anomaly analysis

![Forecast laboratory](assets/dashboard_prediction.png)
![Independent holdout comparison](assets/dashboard_model_comparison.png)
![Retrospective clusters and anomaly flags](assets/dashboard_anomalies.png)

### Geography, city comparison, transparency

![Geospatial explorer](assets/dashboard_geospatial.png)
![Regional comparison](assets/dashboard_comparison.png)
![Data source coverage](assets/dashboard_sources.png)

### Responsive layouts

<p align="center"><img src="assets/dashboard_mobile.png" alt="390 by 844 mobile view" width="300"> <img src="assets/dashboard_tablet.png" alt="768 by 1024 tablet view" width="460"></p>

## Verification

- All eight pages were rendered at 1440×1000, 768×1024 and 390×844: 24 page/viewport checks, zero application exceptions, no horizontal document/main/chart overflow.
- Real browser station selection focused the University of North Bengal marker at its actual coordinates (26.713375° N, 88.358185° E) and adjusted map zoom. Actual Malda seven-day selection displayed the existing Prophet model.
- Fully visible start/end date control on all three viewport sizes.
- All 11 prior tests plus 2 new interaction/missing-snapshot checks passed (13 total). The added test exercises city/date, map station, road and clustering controls, indicator/resolution, separate reference measurement selection and model/origin inspection.
- Before/after recursive SHA-256 fingerprints matched for all 252 raw-data/sidecar files, 19 processed-data files, 13 files in the research source tree and 11 verified-run report files. The reference benchmark audit passed for 126 source hashes, 9,936 observed/predicted pairs and 60 metric rows. MAE, RMSE and R² maximum reference difference = 0.
- No training rerun, data replacement, source-method change or new Python dependency was required.

The standard project launch command remains unchanged. The design QA preview was served locally on port 8505. No new public deployment is asserted.
