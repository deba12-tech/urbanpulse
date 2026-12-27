"""UrbanPulse research dashboard — presentation only; pipeline remains unchanged."""
from pathlib import Path
import json,os,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.data.prepare import OUT as DEFAULT_OUT
from app.design import (
    init_style,brand,sidebar_label,sidebar_scope,heading,evidence,section,note,empty,metrics,
    fmt,chart,line,box,bars,data_table,map_view,station_focus,station_inventory,footer,
    COLORS,PALETTE,LABELS,FOREST,TERRACOTTA,SLATE,OCHRE,INK,MUTED,GRID,PAPER
)
OUT=Path(os.environ.get("URBANPULSE_DATA_DIR",str(DEFAULT_OUT))).expanduser().resolve()
st.set_page_config(page_title="UrbanPulse | Environmental Field Atlas",page_icon=str(ROOT/"app/assets/urbanpulse.svg"),layout="wide")
init_style()

@st.cache_data(show_spinner=False)
def read(path,mtime):
    p=Path(path)
    return pd.read_parquet(p) if p.suffix==".parquet" else pd.read_csv(p)

def get(name):
    p=OUT/name
    if not p.exists():return pd.DataFrame()
    try:return read(str(p),p.stat().st_mtime)
    except (OSError,ValueError,ImportError):
        note("Data file unreadable",f"{name} could not be read. Check the prepared snapshot.","error")
        return pd.DataFrame()

def jget(name):
    p=OUT/name
    try:return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError,ValueError):return {}

def station_columns():
    return {
        "station":st.column_config.TextColumn("Monitoring station",width="large"),
        "latitude":st.column_config.NumberColumn("Latitude",format="%.4f"),
        "longitude":st.column_config.NumberColumn("Longitude",format="%.4f"),
        "aqi":st.column_config.NumberColumn("Median study AQI",format="%.1f"),
        "pm25":st.column_config.NumberColumn("Mean PM2.5 (µg/m³)",format="%.2f"),
        "valid_aqi":st.column_config.NumberColumn("Valid AQI hours",format="%d")
    }

from app.public_results import available as public_available, show_public_results

if os.environ.get("URBANPULSE_PUBLIC_RESULTS")=="1" and public_available():
    show_public_results()
    st.stop()

from app.snapshot import configured as snapshot_configured, hosted_path, SnapshotError

if "URBANPULSE_DATA_DIR" not in os.environ and not (OUT/"station_hourly.parquet").is_file() and snapshot_configured():
    try:
        with st.spinner("Opening verified private research snapshot.",show_time=False):
            OUT=hosted_path()
    except SnapshotError:
        note("Hosted data temporarily unavailable","Private snapshot access or integrity needs checking. Showing published research results instead.", "caution")

with st.spinner("Reading the verified research snapshot…",show_time=False):
    daily=get("city_daily.parquet")
    hourly=get("city_hourly.parquet")
    station=get("station_hourly.parquet")
    summary=jget("summary.json")
if daily.empty or hourly.empty or station.empty:
    if "URBANPULSE_DATA_DIR" not in os.environ and public_available():
        show_public_results()
        st.stop()
    heading("SETUP","UrbanPulse","Run the data collection and preparation pipeline first. No placeholder data is shown.")
    note("Verified snapshot required","The dashboard reads existing city_daily, city_hourly and station_hourly datasets. Restore or prepare the authorized data snapshot before exploring.","caution")
    st.code("python -m src.data.collect\npython -m src.data.prepare\nstreamlit run app/main.py")
    st.stop()
for frame,col in [(daily,"date"),(hourly,"timestamp"),(station,"timestamp")]:
    frame[col]=pd.to_datetime(frame[col])
daily["season"]=daily.date.dt.month.map(lambda m:"Winter" if m in (12,1,2) else "Pre-monsoon" if m in (3,4,5) else "Monsoon" if m in (6,7,8,9) else "Post-monsoon")
cities=["Siliguri","Malda","Kolkata"]
pages=["Overview","Air Quality Intelligence","Weather Intelligence","Traffic Intelligence","Predictive Analytics","Geospatial Explorer","City Comparison","Data Sources & Methodology"]
brand()
page=st.sidebar.radio("Explore",pages,label_visibility="collapsed")
sidebar_label("Study scope")
city=st.sidebar.selectbox("Focus city",cities)
lo=daily.date.min().date();hi=daily.date.max().date()
rng=st.sidebar.date_input("Historical period",value=(lo,hi),min_value=lo,max_value=hi)
if isinstance(rng,(tuple,list)) and len(rng)==2:start,end=map(pd.Timestamp,rng)
else:
    start,end=pd.Timestamp(lo),pd.Timestamp(hi)
    st.sidebar.caption("Select both dates to apply a period.")
sidebar_scope(lo,hi)
all_d=daily[daily.date.between(start,end)]
d=all_d[all_d.city==city]
h=hourly[(hourly.city==city)&hourly.timestamp.between(start,end+pd.Timedelta(days=1)-pd.Timedelta(seconds=1))]
s=station[(station.city==city)&station.timestamp.between(start,end+pd.Timedelta(days=1)-pd.Timedelta(seconds=1))]
# Preserve the original selected-range station-level aggregations exactly.
ss=s.groupby(["city","station_id","station","latitude","longitude"],as_index=False).agg(aqi=("aqi","median"),valid_aqi=("aqi","count"),pm25=("pm25","mean"))

if page=="Overview":
    heading("01 / Regional overview","Urban environmental pulse","A geographic briefing on historical air quality, monitoring coverage and seasonal variation across three West Bengal cities.",city,start,end)
    evidence("ARCHIVED STUDY",f"{fmt(summary.get('station_observations',np.nan))} cleaned station-hour records",f"{fmt(station.station_id.nunique())} monitoring stations",f"{lo:%d %b %Y} — {hi:%d %b %Y}")
    last=d.dropna(subset=["aqi"]).sort_values("date").tail(1)
    latest=last.date.iloc[0].strftime("%d %b %Y") if len(last) else "No valid daily AQI"
    metrics("overview",[
        (f"{city} / last daily AQI",fmt(last.aqi.iloc[0],1) if len(last) else "—",latest+"; study aggregation, not official AQI."),
        ("Mean PM2.5 · µg/m³",fmt(d.pm25.mean(),1),"Mean of the selected city's daily study PM2.5 values."),
        ("Selected station-hours",fmt(len(s))),
        ("Days in selected series",fmt(len(d)))])
    section("FIELD MAP / MONITORING NETWORK",f"{city} monitoring network","Station medians for the selected dates, with mapped infrastructure as geographic context.")
    left,right=st.columns([2.4,1],gap="medium")
    with right:
        roads=st.toggle("Major road overlay",value=True,key="overview_roads")
        selected=station_focus(ss,city,"overview")
        station_inventory(ss)
    with left:
        map_view(ss,city,OUT,roads=roads,selected=selected,height=370,key="overview_map")
    section("TEMPORAL RECORD","Air quality trajectory","The same daily study statistic across all three cities and the selected period.")
    line(all_d,"date","aqi","Daily study AQI",height=350,key="overview_history")
    a,b=st.columns([1,1.35],gap="medium")
    with a:
        section("REGIONAL COMPARISON","City means","Selected period, available daily AQI.")
        means=all_d.groupby("city",as_index=False).agg(aqi=("aqi","mean"),days=("aqi","count"))
        bars(means,"city","aqi","Mean daily study AQI",height=265,key="overview_comparison")
        if not means.empty:data_table(means,{"city":"City","aqi":st.column_config.NumberColumn("Mean AQI",format="%.2f"),"days":"Valid days"},key="overview_mean_table")
    with b:
        section("SEASONAL RECORD","Seasonal distribution","Observed daily AQI by season and city.")
        box(all_d,"aqi",height=330,key="overview_seasons")
    note("How to read the study AQI","Daily AQI is the mean of available hourly station medians with at least 18 observed hours. It is not official city AQI.")

elif page=="Air Quality Intelligence":
    heading("02 / Atmospheric record",f"{city} air quality intelligence","Measured particulate trends, source-reported AQI and independent reference-monitor measurements.",city,start,end)
    metrics("air",[("Mean daily study AQI",fmt(d.aqi.mean(),1)),("Mean PM2.5 · µg/m³",fmt(d.pm25.mean(),1)),("Mean PM10 · µg/m³",fmt(d.pm10.mean(),1))])
    section("OBSERVATION SERIES","Particulate & AQI record","Choose the statistic and temporal resolution. Missing values are never filled with simulated readings.")
    a,b=st.columns([2,1],gap="medium")
    with a:met=st.selectbox("Indicator",["aqi","pm25","pm10"],format_func=lambda x:{"aqi":"AQI study aggregate","pm25":"PM2.5 (µg/m³)","pm10":"PM10 (µg/m³)"}[x])
    with b:gr=st.radio("Resolution",["Daily","Hourly"],horizontal=True)
    line(d if gr=="Daily" else h,"date" if gr=="Daily" else "timestamp",met,LABELS[met],height=410,key="air_series")
    a,b=st.columns([1.15,1],gap="medium")
    with a:
        section("SEASONAL BEHAVIOR","Seasonal distribution","Boxplots summarize the selected period; extremes remain visible.")
        box(d,met,height=330,key="air_seasons")
    with b:
        section("SITE DIFFERENCES","Station differences","Median station study AQI, not an official classification.")
        bars(ss,"station","aqi","Median study AQI",height=320,key="air_station",sort=True)
        if not ss.empty:
            data_table(ss[["station","aqi","valid_aqi"]],station_columns(),key="air_station_table")
    section("SEPARATE REFERENCE DATASET","OpenAQ / CPCB reference measurements","Reference instrument values remain separate from the WBPCB sensor-hour time series.")
    ref=get("reference.parquet")
    if not ref.empty:
        ref["timestamp_local"]=pd.to_datetime(ref.timestamp_local)
        ref=ref[(ref.city==city)&ref.timestamp_local.between(start,end+pd.Timedelta(days=1))]
    if ref.empty:
        empty("No verified reference-monitor values for this city/date range. CO and O₃ are not simulated.")
    else:
        a,b=st.columns([1.3,1],gap="medium")
        with a:param=st.selectbox("Reference parameter",sorted(ref.parameter.unique()))
        r=ref[ref.parameter==param].copy()
        with b:unit=st.selectbox("Source unit",sorted(r.units.dropna().unique()))
        r=r[r.units==unit];r["date"]=r.timestamp_local.dt.normalize()
        line(r.groupby(["date","city"],as_index=False).value.mean(),"date","value",f"{param.upper()} ({unit})",height=320,key="air_reference")
    note("Source boundary","Raw WBPCB NO₂ and SO₂ are retained with unverified source units. Reference values remain a separate station dataset.")

elif page=="Weather Intelligence":
    heading("03 / Meteorological context",f"{city} weather intelligence","Observed external conditions and gauge-derived rainfall. The time series retain their separate observational and spatial contexts.",city,start,end)
    metrics("weather",[("Mean temperature · °C",fmt(d.temperature.mean(),1)),("Mean relative humidity · %",fmt(d.humidity.mean(),1)),("Rainfall grid-days",fmt(d.rainfall_mm.notna().sum() if "rainfall_mm" in d else 0))])
    section("SURFACE CONDITIONS","Temperature & relative humidity","The observed station-derived daily series, aligned over the selected period.")
    a,b=st.columns(2,gap="medium")
    with a:
        st.markdown("**Temperature · °C**")
        line(d,"date","temperature","Temperature (°C)",height=315,key="weather_temperature",color=SLATE)
    with b:
        st.markdown("**Relative humidity · %**")
        line(d,"date","humidity","Relative humidity (%)",height=315,key="weather_humidity",color=FOREST)
    section("GAUGE-DERIVED RAINFALL","IMD rainfall · 1° grid estimate","The nearest grid cell estimates local rainfall, not a city rain gauge.")
    if "rainfall_mm" in d and d.rainfall_mm.notna().any():
        rain=d.dropna(subset=["rainfall_mm"])
        fig=go.Figure(go.Bar(x=rain.date,y=rain.rainfall_mm,marker=dict(color=SLATE,line=dict(width=0)),name="IMD grid estimate",
            hovertemplate="%{x|%d %b %Y}<br>Rainfall estimate: %{y:.2f} mm<extra></extra>"))
        fig.update_layout(yaxis_title="Grid rainfall (mm)",xaxis_title=None,bargap=.12)
        chart(fig,365,key="weather_rain",showlegend=False)
    else:empty("No verified rainfall grid values in selected dates.")
    note("Coverage limitation","IMD 2023–2025; 2026 rainfall unavailable. Values represent the nearest grid cell, not a direct city rain gauge.")
    a,b=st.columns([1.5,1],gap="medium")
    with a:
        section("WIND OBSERVATIONS","Wind speed","Available hourly measurements, with gaps preserved.")
        line(h,"timestamp","wind_speed","Wind speed (m/s)",height=325,key="weather_wind",color=SLATE)
    with b:
        section("DIRECTION DISTRIBUTION","Wind direction","Only positive recorded wind speed contributes.")
        w=h.loc[(h.wind_speed>0)&h.wind_direction.notna()].copy()
        if not w.empty:
            w["direction_bin"]=(w.wind_direction/22.5).round()*22.5%360
            rose=w.groupby("direction_bin",as_index=False).size()
            fig=go.Figure(go.Barpolar(r=rose["size"],theta=rose.direction_bin,width=19,
                marker=dict(color=FOREST,line=dict(color=PAPER,width=1)),
                hovertemplate="Direction: %{theta}°<br>Valid readings: %{r:,}<extra></extra>"))
            fig.update_layout(polar=dict(bgcolor=PAPER,radialaxis=dict(gridcolor=GRID,tickfont=dict(size=10),angle=0),
                angularaxis=dict(rotation=90,direction="clockwise",tickmode="array",tickvals=[0,45,90,135,180,225,270,315],ticktext=["N","NE","E","SE","S","SW","W","NW"],gridcolor=GRID,tickfont=dict(size=11))))
            chart(fig,325,axes=False,margin=dict(l=34,r=34,t=25,b=25),key="weather_rose",showlegend=False)
        else:empty("No positive wind-speed observations with direction in this selection.")
    section("EXPLORATORY ASSOCIATION","Spearman association","Pairwise associations from the available daily values; association is descriptive, not causal.")
    cols=[x for x in ["aqi","pm25","temperature","humidity","rainfall_mm"] if x in d and d[x].notna().sum()>2]
    if len(cols)>1:
        corr=d[cols].corr(method="spearman")
        names=[{"aqi":"AQI","pm25":"PM2.5","temperature":"Temp.","humidity":"RH","rainfall_mm":"Rainfall"}[x] for x in cols]
        z=corr.to_numpy()
        text=np.where(np.isfinite(z),np.vectorize(lambda x:f"{x:.2f}")(z),"—")
        fig=go.Figure(go.Heatmap(z=z,x=names,y=names,zmin=-1,zmax=1,colorscale=[[0,"#a64d34"],[.5,"#f4f4ed"],[1,"#275c45"]],
            text=text,texttemplate="%{text}",colorbar=dict(title="ρ",thickness=14),hovertemplate="%{x} × %{y}<br>Spearman ρ: %{z:.3f}<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        chart(fig,360,axes=False,margin=dict(l=90,r=60,t=17,b=45),key="weather_corr",showlegend=False)
    else:empty("Insufficient verified daily variables to compute association.")

elif page=="Traffic Intelligence":
    heading("04 / Urban infrastructure",f"{city} road network intelligence","Mapped road geometry and study-window infrastructure density, without treating static roads as measured traffic.",city,start,end)
    note("Infrastructure evidence only","No verified traffic volume, congestion or speed series was acquired. Road density is mapped infrastructure, not traffic volume.","caution")
    road=get("road_metrics.csv")
    if not road.empty:
        rr=road[road.city==city]
        if not rr.empty:
            row=rr.iloc[0]
            metrics("traffic",[("Mapped road length · km",fmt(row.mapped_road_km,1)),("Study area · km²",fmt(row.study_area_km2,1)),("Road density · km/km²",fmt(row.density_km_per_km2,2))])
    else:empty("Road geometry and study-window statistics not yet available.")
    section("ROAD ATLAS / MONITORING CONTEXT","Mapped road network","Explore major roads and the geographic relationships of verified station locations.")
    left,right=st.columns([2.25,1],gap="medium")
    with right:
        allroads=st.checkbox("Include residential and unclassified roads")
        selected=station_focus(ss,city,"traffic")
        station_inventory(ss)
    with left:map_view(ss,city,OUT,roads=True,all_roads=allroads,selected=selected,height=450,key="traffic_map")
    section("COMPARATIVE INFRASTRUCTURE","Road density by city","Study windows, projected road length per square kilometer. Not observed traffic.")
    if not road.empty:
        bars(road,"city","density_km_per_km2","Mapped road km / study km²",height=270,decimals=2,key="traffic_density")
        data_table(road,{"city":"City","mapped_road_km":st.column_config.NumberColumn("Road length (km)",format="%.1f"),"study_area_km2":st.column_config.NumberColumn("Study area (km²)",format="%.1f"),"density_km_per_km2":st.column_config.NumberColumn("Density (km/km²)",format="%.2f")},key="traffic_table")
    else:empty()
elif page=="Predictive Analytics":
    heading("05 / Forecast laboratory",f"{city} predictive analytics","Chronological model evaluation, recursive forecast paths and retrospective anomalies. Observations and predictions are kept distinct.",city,start,end)
    scores=get("model_metrics.csv");future=get("forecasts.parquet");back=get("backtest_predictions.parquet")
    gran=st.radio("Forecast window",["hourly","daily"],format_func=lambda x:"24-hour AQI" if x=="hourly" else "7-day AQI",horizontal=True)
    m=scores[(scores.city==city)&(scores.granularity==gran)] if not scores.empty else pd.DataFrame()
    if m.empty:
        empty("Models for this city and horizon are not trained yet. Run the forecasting pipeline.")
    else:
        hold=m[m.split=="holdout"];selected=hold[hold.selected_on_validation.astype(str).str.lower().isin(["true","1"])]
        if not selected.empty:
            q=selected.iloc[0]
            metrics("forecast",[("Selected on validation",q.model,"Selection used validation MAE only."),
                ("Holdout MAE · AQI points",fmt(q.mae,2),"Lower is better."),
                ("Holdout RMSE · AQI points",fmt(q.rmse,2),"Lower is better."),
                ("Holdout R²",fmt(q.r2,3),"Higher is better; negative is possible.")])
            base=hold[hold.model=="Persistence"]
            if q.r2<0:
                note("Limited holdout generalisation","The validation-selected model has negative holdout R². This is an exploratory forecast, not a reliable operational prediction.","caution")
            if not base.empty and q.mae>base.mae.iloc[0]:
                note("Baseline comparison",f"The validation-selected model had a higher holdout MAE ({q.mae:.2f}) than persistence ({base.mae.iloc[0]:.2f}). We retain the original validation-based selection.","caution")
        section("FORECAST TRACE / FROZEN STUDY RUN","Forecast from latest observation","The forecast origin and output are fixed to the verified research run, independent of the exploratory date filter.")
        if not future.empty:
            f=future[(future.city==city)&(future.granularity==gran)].sort_values("timestamp")
            if not f.empty:
                origin=pd.Timestamp(f.origin.iloc[0])
                evidence("MODEL OUTPUT",f"Origin {origin:%d %b %Y %H:%M} IST",f"{f.model.iloc[0]}",f"{len(f)} predicted steps")
                hist=(hourly.loc[hourly.city==city,["timestamp","aqi"]].rename(columns={"timestamp":"date"}) if gran=="hourly" else daily[daily.city==city]).sort_values("date").tail(72 if gran=="hourly" else 28)
                fig=go.Figure()
                fig.add_vrect(x0=origin,x1=f.timestamp.max(),fillcolor="#f0e0d2",opacity=.28,layer="below",line_width=0)
                fig.add_shape(type="line",xref="x",yref="paper",x0=origin,x1=origin,y0=0,y1=1,line=dict(color="#776f60",width=1.5,dash="dot"))
                fig.add_annotation(x=origin,y=.97,yref="paper",text="Forecast origin",showarrow=False,xanchor="left",xshift=5,font=dict(size=10,color="#776451"),bgcolor="#fcfcf7")
                fig.add_trace(go.Scatter(x=hist.date,y=hist.aqi,name="Historical study statistic",mode="lines",line=dict(color=FOREST,width=2.2),connectgaps=False,
                    hovertemplate="%{x|%d %b %Y %H:%M}<br>Observed study AQI: %{y:.2f}<extra></extra>"))
                if f.empirical_low.notna().any():
                    fig.add_trace(go.Scatter(x=f.timestamp,y=f.empirical_low,line=dict(width=0),showlegend=False,hoverinfo="skip"))
                    fig.add_trace(go.Scatter(x=f.timestamp,y=f.empirical_high,line=dict(width=0),fill="tonexty",fillcolor="rgba(166,77,52,.16)",
                        name="Empirical residual band",hovertemplate="Residual upper bound: %{y:.2f}<extra></extra>"))
                fig.add_trace(go.Scatter(x=f.timestamp,y=f.predicted_aqi,name=f"{f.model.iloc[0]} forecast",line=dict(color=TERRACOTTA,width=2.5,dash="dash"),
                    mode="lines+markers",marker=dict(size=5),hovertemplate="%{x|%d %b %Y %H:%M}<br>Predicted study AQI: %{y:.2f}<extra></extra>"))
                fig.update_layout(yaxis_title="Study AQI",xaxis_title="Observation / forecast time (IST)")
                chart(fig,430,hovermode="x unified",margin=dict(l=46,r=22,t=73,b=42),key="forecast_trace",showlegend=True)
                note("Uncertainty definition","The 10th–90th percentile validation residual band is empirical; it is not a calibrated confidence interval. Shaded future region contains model outputs, not actual readings.")
            else:empty("No fixed forecast steps for this city and horizon.")
        else:empty("No model forecast outputs are available.")
        section("INDEPENDENT EVALUATION","Independent holdout comparison","Lower mean absolute error is better. The selected model is determined by validation, not holdout hindsight.")
        if not hold.empty:
            bars(hold.sort_values("mae"),"model","mae","Holdout MAE (AQI points)",height=310 if len(hold)<5 else 365,decimals=2,selected_col="selected_on_validation",key="forecast_comparison")
            st.caption("Forest green: selected using validation MAE. Ochre: persistence baseline when not selected. Muted bars: other candidate models.")
        with st.expander("Complete validation & holdout scorecard",expanded=True):
            data_table(m[["split","model","mae","rmse","r2","evaluation_origins","n_comparisons","selected_on_validation"]].sort_values(["split","mae"]),
                {"split":"Split","model":"Model","mae":st.column_config.NumberColumn("MAE",format="%.3f"),"rmse":st.column_config.NumberColumn("RMSE",format="%.3f"),
                 "r2":st.column_config.NumberColumn("R²",format="%.3f"),"evaluation_origins":"Origins","n_comparisons":"Observed pairs","selected_on_validation":"Validation-selected"},key="forecast_metrics")
        section("ROLLING-ORIGIN INSPECTION","Actual vs predicted · holdout rolling origin","Inspect the observed and predicted path at any recorded holdout forecast origin.")
        if not back.empty:
            b=back[(back.city==city)&(back.granularity==gran)&(back.split=="holdout")]
            if not b.empty:
                c1,c2=st.columns([1,1.2],gap="medium")
                with c1:chosen=st.selectbox("Inspect model",sorted(b.model.unique()))
                p=b[b.model==chosen]
                with c2:origin=st.selectbox("Origin",sorted(p.origin.unique()),format_func=lambda x:str(pd.Timestamp(x)))
                p=p[p.origin==origin].sort_values("timestamp")
                fig=go.Figure()
                for name,col,color,dash in [("Actual","actual",FOREST,"solid"),("Predicted","predicted",TERRACOTTA,"dash")]:
                    fig.add_trace(go.Scatter(x=p.timestamp,y=p[col],name=name,mode="lines+markers",line=dict(color=color,width=2.4,dash=dash),
                        marker=dict(size=5),hovertemplate="%{x|%d %b %Y %H:%M}<br>"+name+" AQI: %{y:.2f}<extra></extra>"))
                fig.update_layout(yaxis_title="Study AQI",xaxis_title="Target time (IST)")
                chart(fig,350,hovermode="x unified",key="forecast_origin",showlegend=True)
            else:empty("No verified holdout origin pairs for this city and horizon.")
        else:empty("No verified rolling-origin predictions available.")
        st.caption("Selection uses validation MAE only; the later holdout is evaluated separately; missing targets are not imputed.")
    section("RETROSPECTIVE ANALYSIS / SELECTED DATE RANGE","Clustering and anomaly detection","Explore already-computed cluster labels and Isolation Forest unusual-day flags in the historical selection.")
    pat=get("patterns.parquet")
    if not pat.empty:
        pat=pat[pat.city==city].merge(d[["city","date","aqi","temperature","humidity"]],on=["city","date"]).sort_values("date")
        if not pat.empty:
            cl=st.selectbox("Clustering algorithm",["kmeans_cluster","dbscan_cluster"],format_func=lambda x:"K-Means" if x=="kmeans_cluster" else "DBSCAN")
            pat[cl]=pat[cl].astype(str)
            flags=pat[pat.anomaly]
            a,b=st.columns([1.3,1],gap="medium")
            with a:
                st.markdown("**Cluster distribution**")
                palette={v:("#aeb9ad" if v=="-1" else PALETTE[i%len(PALETTE)]) for i,v in enumerate(sorted(pat[cl].unique()))}
                fig=px.scatter(pat,x="temperature",y="aqi",color=cl,color_discrete_map=palette,hover_data=["date","humidity"],
                    labels={"temperature":"Temperature (°C)","aqi":"Study AQI",cl:"Cluster","date":"Date","humidity":"Humidity (%)"})
                fig.update_traces(marker=dict(size=5,opacity=.58,line=dict(width=0)))
                chart(fig,340,key="forecast_clusters")
            with b:
                st.markdown("**Flag register**")
                st.metric("Isolation Forest unusual days",len(flags),help="Existing retrospective unusual-day flags. Not verified hazardous events.")
                note("Flag interpretation","An unusual-day flag signals statistical rarity in the study features, not a verified pollution event.")
                if not flags.empty:
                    data_table(flags[["date","aqi","temperature","humidity","anomaly_score"]].sort_values("anomaly_score",ascending=False).head(20),
                        {"date":st.column_config.DateColumn("Date",format="YYYY-MM-DD"),"aqi":st.column_config.NumberColumn("Study AQI",format="%.1f"),
                        "temperature":st.column_config.NumberColumn("Temp. °C",format="%.1f"),"humidity":st.column_config.NumberColumn("RH %",format="%.1f"),
                        "anomaly_score":st.column_config.NumberColumn("Anomaly score",format="%.3f")},height=260,key="forecast_flags")
                else:empty("No unusual days flagged in this historical selection.")
            section("TEMPORAL CONTEXT","Unusual days in the observed series","Markers show existing anomaly flags against the observed AQI trajectory.")
            fig=go.Figure(go.Scatter(x=pat.date,y=pat.aqi,mode="lines",line=dict(color="#82978a",width=1.5),name="Observed study AQI",connectgaps=False))
            if not flags.empty:
                fig.add_trace(go.Scatter(x=flags.date,y=flags.aqi,mode="markers",name="Isolation Forest flags",
                    marker=dict(color=TERRACOTTA,size=7,line=dict(color=PAPER,width=1)),customdata=flags.anomaly_score,
                    hovertemplate="%{x|%d %b %Y}<br>Study AQI: %{y:.1f}<br>Anomaly score: %{customdata:.3f}<extra></extra>"))
            fig.update_layout(yaxis_title="Study AQI",xaxis_title="Historical date")
            chart(fig,300,key="forecast_anomaly_timeline",showlegend=True)
        else:empty("No cluster records in this historical date range.")
    else:empty("No acquired cluster or anomaly records.")

elif page=="Geospatial Explorer":
    heading("06 / Geographic intelligence",f"{city} geospatial explorer","Verified monitoring coordinates, spatial differences and the mapped road network. Focus an observed station for geographic detail.",city,start,end)
    evidence("MAP SCOPE","WGS84 monitoring locations",f"{len(ss)} sites in the date selection","Mapped roads from OpenStreetMap")
    section("GEOGRAPHIC REGISTER","Observed monitoring geography","The station color represents median study AQI. No continuous surface or inferred exposure is drawn.")
    a,b=st.columns([2.5,1],gap="medium")
    with b:
        roads=st.toggle("Overlay major roads",value=True)
        selected=station_focus(ss,city,"geo")
        station_inventory(ss)
    with a:map_view(ss,city,OUT,roads=roads,selected=selected,height=510,key="geo_map")
    section("STATION EVIDENCE","Observed station differences","Station coordinates, median AQI, mean PM2.5 and valid hours for the selected dates.")
    data_table(ss[["station","latitude","longitude","aqi","pm25","valid_aqi"]].sort_values("aqi",ascending=False),station_columns(),key="geo_table")
    note("Interpretation boundary","Higher station medians are candidates for research, not verified emission or traffic hotspots. Spatial coverage is the sampled monitoring network, not city-wide exposure.")

elif page=="City Comparison":
    heading("07 / Regional comparison","One region. Three urban profiles.","Compare Siliguri, Malda and Kolkata under the same selected period and shared study methodology.", "All cities",start,end)
    opts={"aqi":"AQI study mean","pm25":"PM2.5 (µg/m³)","pm10":"PM10 (µg/m³)","temperature":"Temperature (°C)","humidity":"Humidity (%)","rainfall_mm":"IMD rainfall (mm)"}
    met=st.selectbox("Compare indicator",[k for k in opts if k in all_d],format_func=opts.get)
    entries=[]
    for ci in cities:
        x=all_d[all_d.city==ci]
        entries.append((ci,fmt(x[met].mean(),1),f"{x[met].notna().sum()} valid days; {opts[met]}"))
    metrics("compare",entries)
    section("ALIGNED OBSERVATION WINDOW","Comparative historical record",f"{opts[met]} — each city uses the same date selection; missing observations remain gaps.")
    line(all_d,"date",met,opts[met],height=420,key="compare_series")
    a,b=st.columns([1.4,1],gap="medium")
    with a:
        section("SEASONAL CONTRAST","Seasonal differences","Distribution across common seasons and cities.")
        box(all_d,met,height=350,key="compare_seasons")
    with b:
        section("DATA COVERAGE","Comparison summary","Mean, median, standard deviation and count of valid daily values.")
        data_table(all_d.groupby("city")[met].agg(["mean","median","std","count"]).reset_index(),
            {"city":"City","mean":st.column_config.NumberColumn("Mean",format="%.2f"),"median":st.column_config.NumberColumn("Median",format="%.2f"),"std":st.column_config.NumberColumn("Std. dev.",format="%.2f"),"count":"Valid days"},key="compare_summary")
        note("Comparability","Station coverage and instrument differences affect comparisons. Rainfall is a grid-derived estimate.")

else:
    heading("08 / Research transparency","Data sources & methodology","Inspect the source inventory, coverage, method and original model evaluation. No synthetic production observations are included.","All cities",start,end)
    evidence("PROVENANCE",f"{fmt(summary.get('source_files',np.nan))} acquired source files",f"{fmt(summary.get('station_observations',np.nan))} cleaned station-hour records",f"{fmt(summary.get('reference_measurements',np.nan))} separate reference measurements")
    section("OBSERVATION INTEGRITY","Station coverage and quality","Station coverage is computed within the respective recorded spans, not assumed complete.")
    q=get("station_quality.csv")
    if not q.empty:
        cov=q.copy()
        cov["coverage_pct"]=cov.aqi_coverage*100
        cov["station_label"]=cov.city+" / "+cov.station
        def compact_site(row):
            ci=row.city
            name=str(row.station).title().replace("Wbpcb","WBPCB").replace("C.U","CU")
            name=name.replace(ci+" ","").replace(", "+ci,"")
            name=name.replace("University Of North Bengal","North Bengal Univ.").replace("Presidency University","Presidency Univ.").replace("Municipality","Municip.").replace("Vivekananda College For Women, Barisha","Vivekananda Women’s Coll.")
            return f"{ci} / {name}"
        cov["display_station"]=cov.apply(compact_site,axis=1)
        bars(cov,"station_label","coverage_pct","Valid AQI coverage (% of station span)",height=445,key="sources_coverage",display_col="display_station",suffix="%",left_margin=155)
        data_table(q[["city","station","raw_rows","clean_rows","duplicates","missing_hours","aqi_valid","aqi_coverage","first","last"]],
            {"city":"City","station":st.column_config.TextColumn("Monitoring station",width="large"),"raw_rows":"Raw rows","clean_rows":"Clean rows","duplicates":"Duplicates","missing_hours":"Missing hours","aqi_valid":"Valid AQI","aqi_coverage":st.column_config.NumberColumn("Valid AQI fraction",format="%.4f"),"first":"First date","last":"Last date"},key="sources_quality")
    else:empty("Station-quality records have not been prepared.")
    section("STUDY RECORD","Snapshot summary & source provenance","Inspect the exact prepared summary and download the underlying provenance/quality registers.")
    with st.expander("Prepared dataset summary",expanded=False):
        st.json(summary,expanded=True)
    mf=OUT/"source_manifest.json"
    a,b=st.columns(2,gap="medium")
    with a:
        if mf.exists():st.download_button("Download provenance manifest",mf.read_bytes(),"source_manifest.json","application/json",key="manifest_download")
        else:empty("Source manifest unavailable.")
    with b:
        if not q.empty:st.download_button("Download data-quality report",q.to_csv(index=False),"station_quality.csv","text/csv",key="quality_download")
    section("RESEARCH DOCUMENTATION","Methods & model evaluation","Original source descriptions and modeling limitations, without changes to the underlying research conclusions.")
    for filename in ["DATA_SOURCES.md","METHODOLOGY.md","MODEL_EVALUATION.md"]:
        p=ROOT/"docs"/filename
        with st.expander(filename,expanded=filename=="DATA_SOURCES.md"):
            if p.exists():st.markdown(p.read_text(encoding="utf-8"))
            else:empty("Documentation file unavailable.")
footer()
