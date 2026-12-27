"""Public research-results mode: uses only the already published aggregate artifacts."""
from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.design import (brand, sidebar_label, sidebar_scope, heading, evidence, section,
    note, metrics, fmt, chart, bars, data_table, footer, COLORS, SEASONS, FOREST, OCHRE)
from src.data.collect import CENTERS

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "verified-run"
ASSETS = ROOT / "docs" / "assets"
CITIES = list(COLORS)
PAGES = ["Overview", "Air Quality Intelligence", "Weather Intelligence",
         "Traffic Intelligence", "Predictive Analytics", "Geospatial Explorer",
         "City Comparison", "Data Sources & Methodology"]
LABELS = {"aqi": "Study AQI", "pm25": "PM2.5 (ug/m3)", "pm10": "PM10 (ug/m3)",
          "temperature": "Temperature (C)", "humidity": "Relative humidity (%)"}
REQUIRED = ("summary.json", "seasonal_summary.csv", "station_quality.csv",
            "road_metrics.csv", "model_metrics.csv", "statistical_analysis.json",
            "forecast_metadata.json", "integrity_audit.json")

def json_report(name):
    return json.loads((REPORT / name).read_text(encoding="utf-8"))

def available():
    return all((REPORT / name).is_file() for name in REQUIRED)

@st.cache_data(show_spinner=False)
def load_reports():
    seasons = pd.read_csv(REPORT / "seasonal_summary.csv", header=[0, 1], index_col=[0, 1])
    seasons.columns = ["_".join(c) for c in seasons.columns]
    seasons = seasons.reset_index()
    return (json_report("summary.json"), seasons,
            pd.read_csv(REPORT / "station_quality.csv"),
            pd.read_csv(REPORT / "road_metrics.csv"),
            pd.read_csv(REPORT / "model_metrics.csv"),
            json_report("statistical_analysis.json"),
            pd.DataFrame(json_report("forecast_metadata.json")),
            json_report("integrity_audit.json"))

def archive_image(filename, caption):
    path = ASSETS / filename
    if path.is_file():
        with st.expander("Full research workspace preview (recorded screenshot)"):
            st.image(str(path), caption=caption, width="stretch")

def seasonal_chart(seasons, indicator, statistic, city=None, key=None):
    frame = seasons if city is None else seasons[seasons.city == city]
    col = f"{indicator}_{statistic}"
    fig = px.bar(frame, x="season", y=col, color="city", barmode="group",
                 category_orders={"season": SEASONS, "city": CITIES},
                 color_discrete_map=COLORS, labels={"season": "", col: f"{statistic.title()} {LABELS[indicator]}"})
    fig.update_traces(hovertemplate="%{x}<br>%{y:.2f}<extra>%{fullData.name}</extra>")
    chart(fig, height=340, key=key, showlegend=city is None)

def coverage(quality, city=None, key="coverage"):
    q = quality.copy() if city is None else quality[quality.city == city].copy()
    q["coverage_pct"] = 100 * q.aqi_coverage
    bars(q, "station", "coverage_pct", "Valid AQI coverage (% of station span)",
         height=290 if city else 440, key=key, decimals=1, suffix="%", left_margin=130)
    data_table(q[["city", "station", "clean_rows", "aqi_valid", "missing_hours", "coverage_pct"]],
               {"coverage_pct": st.column_config.NumberColumn("AQI coverage (%)", format="%.1f"),
                "clean_rows": "Clean station-hours", "aqi_valid": "Valid AQI hours",
                "missing_hours": "Missing hours in recorded span"}, key=key+"_table")

def overview_map(summary, city, key):
    table = pd.DataFrame([dict(city=c, lat=CENTERS[c][0], lon=CENTERS[c][1],
                              observations=summary["city_counts"][c]) for c in CITIES])
    fig = go.Figure()
    for c in CITIES:
        row = table[table.city == c].iloc[0]
        fig.add_trace(go.Scattermap(lat=[row.lat], lon=[row.lon], mode="markers+text", text=[c],
          textposition="top right", name=c, showlegend=False,
          marker=dict(size=18 if c == city else 12, color=COLORS[c]),
          customdata=[[int(row.observations)]],
          hovertemplate="%{text}<br>Clean station-hours: %{customdata[0]:,}<extra>Study window centre</extra>"))
    fig.update_layout(map=dict(style="carto-positron", center=dict(lat=24.7, lon=88.3), zoom=5.7))
    chart(fig, height=385, axes=False, margin=dict(l=0,r=0,t=5,b=0), key=key)
    st.caption("Mapped points are study-window centres, not monitoring stations. Basemap: OpenStreetMap contributors / CARTO.")

def show_public_results():
    summary, seasons, quality, roads, model, stats, forecast, audit = load_reports()
    lo, hi = pd.Timestamp(summary["first_date"]), pd.Timestamp(summary["last_date"])
    brand()
    page = st.sidebar.radio("Explore", PAGES, label_visibility="collapsed", key="public_page")
    sidebar_label("Published study")
    city = st.sidebar.selectbox("Focus city", CITIES, key="public_city")
    sidebar_scope(lo, hi)
    st.sidebar.caption("Public results / fixed study period. Full observation explorer requires an authorized local snapshot.")
    q = quality[quality.city == city]
    info = stats[city]
    title, desc = {
      "Overview": ("Urban environmental pulse", "Published findings from a reproducible regional environmental study."),
      "Air Quality Intelligence": (f"{city} air quality", "Seasonal indicators and station coverage from the published observation summaries."),
      "Weather Intelligence": (f"{city} weather relationships", "Seasonal conditions and measured statistical relationships, not causal conclusions."),
      "Traffic Intelligence": (f"{city} mapped infrastructure", "Comparative road-network measurements, not live vehicle traffic."),
      "Predictive Analytics": (f"{city} forecast evaluation", "Independent holdout metrics, model selection and anomaly summaries."),
      "Geospatial Explorer": ("Regional monitoring coverage", "Three study windows and verified observation coverage by station."),
      "City Comparison": ("Compare the three cities", "Explore published seasonal aggregates using consistent indicators."),
      "Data Sources & Methodology": ("Evidence and reproducibility", "Review how observations, reference instruments and model results were verified.")
    }[page]
    heading(f"{PAGES.index(page)+1:02d} / {page}", title, desc, city, lo, hi)
    evidence("PUBLIC RESEARCH RESULTS", "Verified aggregate outputs", "Fixed archived study period")
    note("Published results edition", "Published aggregates only; no mock data. Full-series filters, forecast paths and station-level maps require the authorized snapshot. Reference measurements are separate from station-hours.", "caution")
    if page == "Overview":
        metrics("public_overview", [("Clean station-hours",fmt(summary["station_observations"])), ("Monitoring stations",fmt(summary["stations"])),
          ("Reference readings",fmt(summary["reference_measurements"]),"Separate OpenAQ measurements, not WBPCB station-hours."), ("City/horizon experiments",fmt(audit["chronological_city_horizon_runs"]))])
        section("REGIONAL FIELD MAP","Study geography","Three West Bengal study-window centres and aggregate station coverage.")
        overview_map(summary, city, "public_overview_map")
        left,right=st.columns([1.2,1],gap="medium")
        with left:
            section("HISTORICAL PATTERN","Seasonal mean study AQI")
            seasonal_chart(seasons,"aqi","mean",key="public_overview_season")
        with right:
            section("OBSERVATION REGISTER","Clean station-hours by city")
            c=pd.DataFrame({"city":CITIES,"count":[summary["city_counts"][c] for c in CITIES]})
            bars(c,"city","count","Clean station-hours",decimals=0,key="public_city_counts")
        archive_image("dashboard_overview.png","Actual full-data dashboard, Siliguri.")
    elif page == "Air Quality Intelligence":
        metrics("public_air",[("Selected city station-hours",fmt(summary["city_counts"][city])),("Monitoring stations",str(len(q))),
            ("Valid AQI hours",fmt(q.aqi_valid.sum())),("Reference readings",fmt(summary["reference_measurements"]),"Separate study-wide OpenAQ measurements.")])
        section("SEASONAL AIR QUALITY","Compare seasonal pollutant summaries")
        indicator=st.selectbox("Indicator",["aqi","pm25","pm10"],format_func=LABELS.get,key="air_indicator")
        statistic=st.radio("Statistic",["mean","median"],horizontal=True,key="air_stat")
        seasonal_chart(seasons,indicator,statistic,city,key="public_air_season")
        section("MONITORING QUALITY","Station-level AQI coverage")
        coverage(quality,city,"public_air_coverage")
        note("Reference data", "58,500 separate November 2025 OpenAQ reference measurements were acquired for Kolkata and Siliguri; no verified Malda reference CO/O3 series. These are not included in the WBPCB station-hour count.")
        archive_image("dashboard_air.png","Full observation explorer, recorded from acquired data.")
    elif page == "Weather Intelligence":
        section("SEASONAL CONDITIONS","Environmental measurements")
        indicator=st.selectbox("Indicator",["temperature","humidity"],format_func=LABELS.get,key="weather_indicator")
        seasonal_chart(seasons,indicator,"mean",city,key="public_weather_season")
        section("STATISTICAL ASSOCIATIONS","Spearman association with daily study AQI","Negative values indicate inverse association; not causation.")
        vals=info["spearman"]
        labels={"pm25":"PM2.5","pm10":"PM10","temperature":"Temperature","humidity":"Humidity","rainfall_mm":"Grid rainfall"}
        fig=go.Figure(go.Bar(x=list(vals.values()),y=[labels[k] for k in vals],orientation="h",
            marker_color=[FOREST if v>=0 else "#a64d34" for v in vals.values()],text=[f"{v:.3f}" for v in vals.values()],textposition="outside",cliponaxis=False))
        fig.update_layout(xaxis_title="Spearman rho",yaxis_title=None);fig.update_xaxes(range=[-1.15,1.15])
        chart(fig,320,key="public_spearman",showlegend=False)
        note("Rainfall coverage","3,288 nearest-grid city-days from 2023-2025; no verified 2026 IMD rainfall. Chart values are published study associations.")
        archive_image("dashboard_weather.png","Full weather workspace, recorded screenshot.")
    elif page == "Traffic Intelligence":
        row=roads[roads.city==city].iloc[0]
        metrics("public_traffic",[("Mapped road length (km)",fmt(row.mapped_road_km,1)),("Study area (km2)",fmt(row.study_area_km2,1)),
            ("Road density (km/km2)",fmt(row.density_km_per_km2,2)),("Mapped ways",fmt(row.way_count))])
        section("INFRASTRUCTURE COMPARISON","Road network across study windows")
        field=st.selectbox("Measure",["density_km_per_km2","mapped_road_km","way_count"],format_func=lambda v: {"density_km_per_km2":"Road density (km/km2)","mapped_road_km":"Mapped road length (km)","way_count":"Mapped ways"}[v])
        bars(roads,"city",field,{"density_km_per_km2":"Road density (km/km2)","mapped_road_km":"Mapped road length (km)","way_count":"Mapped ways"}[field],key="public_roads")
        data_table(roads,key="public_roads_table")
        note("Infrastructure only","Source: OpenStreetMap contributors, ODbL. Road geometry is a geographic proxy; traffic volume and vehicle speed were not acquired.")
        archive_image("dashboard_traffic.png","Published full-workspace road atlas screenshot.")
    elif page == "Predictive Analytics":
        gran=st.radio("Forecast window",["hourly","daily"],format_func=lambda v:"24 hours" if v=="hourly" else "7 days",horizontal=True,key="public_forecast_window")
        h=model[(model.city==city)&(model.granularity==gran)&(model.split=="holdout")]
        sel=h[h.selected_on_validation.astype(str).str.lower().isin(["true","1"])].iloc[0]
        meta=forecast[(forecast.city==city)&(forecast.granularity==gran)].iloc[0]
        metrics("public_forecast",[("Validation-selected model",str(sel.model)),("Holdout MAE",fmt(sel.mae,2)),
            ("Holdout RMSE",fmt(sel.rmse,2)),("Holdout R-squared",fmt(sel.r2,3))])
        section("INDEPENDENT EVALUATION","Holdout model comparison","Selection was made on validation MAE. The later holdout is independent.")
        metric=st.selectbox("Evaluation metric",["mae","rmse","r2"],format_func=lambda m:{"mae":"MAE","rmse":"RMSE","r2":"R-squared"}[m],key="public_eval_metric")
        bars(h,"model",metric,{"mae":"MAE (study AQI points)","rmse":"RMSE (study AQI points)","r2":"R-squared"}[metric],
             selected_col="selected_on_validation",decimals=3 if metric=="r2" else 2,key="public_model_bars",height=340)
        data_table(model[(model.city==city)&(model.granularity==gran)][["split","model","n_comparisons","mae","rmse","r2","bias","selected_on_validation"]],key="public_model_table")
        st.caption(f"Training ends {meta.train_end}; validation ends {meta.validation_end}; holdout ends {meta.holdout_end}. Forecast origin: {meta.forecast_origin} IST.")
        note("Forecast limitations","Seven-day experiments generalize unevenly; negative holdout R-squared is retained. The forecast is retrospective research, not an operational forecast or health advisory. The published screenshot illustrates an empirical residual band, not a calibrated confidence interval.")
        section("RETROSPECTIVE PATTERNS","Clustering and anomaly summary")
        metrics("public_anomalies",[("Isolation Forest unusual days",str(info["anomaly_days"])),("DBSCAN noise days",str(info["dbscan_noise_days"])),("K-means silhouette",fmt(info["kmeans_silhouette"],3))])
        st.caption("Statistical outlier flags are not independently confirmed pollution events.")
        archive_image("dashboard_prediction.png","Full forecast explorer; archived Siliguri model path and empirical residual band.")
        archive_image("dashboard_anomalies.png","Full anomaly analysis, recorded screenshot.")
    elif page == "Geospatial Explorer":
        section("REGIONAL GEOGRAPHY","Study-window locations","Actual city study-window centres; exact station-layer interaction requires the authorized snapshot.")
        overview_map(summary,city,"public_geo")
        section("STATION REGISTER",f"{city} monitoring coverage")
        coverage(quality,city,"public_geo_coverage")
        archive_image("dashboard_geospatial.png","Full station geospatial explorer, archived Siliguri map.")
        archive_image("dashboard_station_focus.png","Full dashboard station selection, University of North Bengal.")
    elif page == "City Comparison":
        section("REGIONAL COMPARISON","Seasonal aggregate measurements","Observed seasonal summaries for the entire archived study.")
        indicator=st.selectbox("Compare indicator",list(LABELS),format_func=LABELS.get,key="public_compare_indicator")
        statistic=st.radio("Statistic",["mean","median"],horizontal=True,key="public_compare_stat")
        seasonal_chart(seasons,indicator,statistic,key="public_compare")
        data_table(seasons[["city","season",f"{indicator}_mean",f"{indicator}_median",f"{indicator}_count"]],key="public_compare_table")
        archive_image("dashboard_comparison.png","Full city comparison workspace, recorded screenshot.")
    else:
        metrics("public_sources",[("Source hashes verified",fmt(audit["source_files_sha256_verified"])),("Duplicates removed",fmt(audit["duplicate_rows_removed"])),
            ("Backtest pairs verified",fmt(audit["observed_backtest_pairs_verified"])),("Metric rows recomputed",fmt(audit["metric_rows_recomputed"]))])
        section("QUALITY ASSESSMENT","All nine stations")
        coverage(quality,key="public_all_coverage")
        section("PROVENANCE","Source registry and methods")
        st.markdown("- [WBPCB historical sensor dashboard](https://aqmsdata.wbpcb.gov.in/hourly): study AQI and meteorological observations, research use only.\n- [OpenAQ archive](https://docs.openaq.org/aws/about): separate reference measurements.\n- [IMD rainfall](https://imdpune.gov.in/cmpg/Griddata/Rainfall_1_NetCDF.html): gridded daily rainfall, 2023-2025.\n- [OpenStreetMap](https://www.openstreetmap.org/copyright): mapped road infrastructure (ODbL).\n- **Method:** chronological 70/15/15 split; rolling-origin evaluation; training-only preprocessing; validation selects the model; later holdout evaluates it.")
        st.markdown("[Source code and complete research documentation](https://github.com/deba12-tech/urbanpulse)")
        archive_image("dashboard_sources.png","Full source quality workspace, recorded screenshot.")
    footer()
