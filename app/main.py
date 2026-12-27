from pathlib import Path
import json,sys,os
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np,pandas as pd,plotly.express as px,plotly.graph_objects as go,streamlit as st
from src.data.collect import CENTERS
from src.data.prepare import OUT as DEFAULT_OUT
OUT=Path(os.environ.get("URBANPULSE_DATA_DIR",str(DEFAULT_OUT))).expanduser().resolve()
st.set_page_config(page_title="UrbanPulse AI | Environmental Intelligence",page_icon="◉",layout="wide")
COLORS={"Siliguri":"#168d80","Malda":"#d97843","Kolkata":"#496bd1"}
st.markdown("""<style>
[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:#f2f6f5}
[data-testid="stSidebar"]{background:#112e35}
[data-testid="stSidebar"] *{color:#f0f7f6!important}
[data-testid="stSidebar"] [data-testid="stSelectbox"] input,[data-testid="stSidebar"] [data-testid="stDateInput"] input,[data-testid="stSidebar"] [data-testid="stDateInput"] span,[data-testid="stSidebar"] [data-testid="stSelectbox"] svg,[data-testid="stSidebar"] [data-testid="stDateInput"] svg{color:#162d35!important;-webkit-text-fill-color:#162d35!important;fill:#162d35!important} [data-testid="stSidebar"] [data-testid="stDateInput"] label *,[data-testid="stSidebar"] [data-testid="stDateInput"] [data-testid="stWidgetLabel"] *{color:#f0f7f6!important;-webkit-text-fill-color:#f0f7f6!important} [data-testid="stAppDeployButton"]{display:none}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:.35rem .25rem;border-bottom:1px solid #25464b}
.block-container {padding-top:4.1rem;padding-bottom:3rem;max-width:1450px}
h1,h2,h3{letter-spacing:-.04em;color:#162d35}
[data-testid="stMetric"]{background:white;border:1px solid #dce8e5;border-radius:14px;padding:16px;min-height:110px;box-shadow:0 3px 10px #153c3c08}
[data-testid="stMetricLabel"]{color:#61747a!important}
[data-testid="stMetricValue"]{color:#163641!important;font-weight:700}
[data-testid="stPlotlyChart"]{background:white;border:1px solid #dce8e5;border-radius:14px;padding:3px}
.kicker{font-size:12px;letter-spacing:.18em;font-weight:800;text-transform:uppercase;color:#168d80;margin:0 0 8px}
.title{font-size:clamp(30px,4.4vw,54px);font-weight:780;letter-spacing:-.055em;line-height:1.06;margin:0;color:#163641}
.sub{font-size:15px;color:#61747a;margin:10px 0 18px;line-height:1.55}
.brand{font-size:28px;font-weight:800;letter-spacing:-.045em;color:#e6f4ee!important;margin:0}
.mark{color:#6bd5b2!important;font-size:10px;letter-spacing:.19em;text-transform:uppercase;line-height:1.7}
.banner{background:#143b41;padding:18px 23px;border-radius:12px;color:#e7f7f4;font-size:14px;margin:10px 0 20px;line-height:1.5}
.banner strong{color:#91e7c4}
</style>""",unsafe_allow_html=True)
@st.cache_data
def read(name,mtime):
    p=OUT/name
    if not p.exists():return pd.DataFrame()
    return pd.read_parquet(p) if name.endswith(".parquet") else pd.read_csv(p)
def get(name):
    p=OUT/name;return read(name,p.stat().st_mtime if p.exists() else 0)
def jget(name):
    p=OUT/name;return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
def heading(k,h,s):st.markdown(f'<div class="kicker">{k}</div><div class="title">{h}</div><div class="sub">{s}</div>',unsafe_allow_html=True)
def fmt(v,d=0):return "—" if pd.isna(v) else f"{v:,.{d}f}"
def chart(fig,height=385):
    fig.update_layout(template="plotly_white",colorway=["#168d80","#d97843","#496bd1","#708d91","#a482bd"],paper_bgcolor="white",plot_bgcolor="white",font=dict(color="#162d35",family="Inter, Arial",size=12),height=height,margin=dict(l=18,r=20,t=40,b=15),legend=dict(orientation="h",y=1.02,x=0))
    fig.update_xaxes(showgrid=False);fig.update_yaxes(gridcolor="#e9efef",zeroline=False)
    st.plotly_chart(fig,width="stretch",theme=None,config={"displaylogo":False})
def line(d,x,y,lab=None):
    if d.empty or y not in d or not d[y].notna().any():st.info("No verified values in this selection.");return
    f=px.line(d.sort_values(x),x=x,y=y,color="city" if "city" in d else None,color_discrete_map=COLORS,labels={y:lab or y})
    f.update_traces(connectgaps=False,line=dict(width=2));chart(f)
def box(d,y):
    if not d.empty and d[y].notna().any():chart(px.box(d,x="season",y=y,color="city",color_discrete_map=COLORS,category_orders={"season":["Winter","Pre-monsoon","Monsoon","Post-monsoon"]}),330)
    else:st.info("No verified values in this selection.")
def mapview(s,city,roads=False,all_roads=False):
    lat,lon=CENTERS[city];f=go.Figure()
    if roads:
        path=OUT/"roads"/f"{city}.geojson"
        if path.exists():
            obj=json.loads(path.read_text(encoding="utf-8"));xs=[];ys=[]
            for fe in obj["features"]:
                if not all_roads and fe["properties"].get("highway") not in {"motorway","trunk","primary","secondary","tertiary"}:continue
                g=fe.get("geometry") or {};coords=g.get("coordinates",[]);paths=[coords] if g.get("type")=="LineString" else coords if g.get("type")=="MultiLineString" else []
                for p in paths:
                    for pt in p:
                        if len(pt)>=2:xs.append(pt[0]);ys.append(pt[1])
                    xs.append(None);ys.append(None)
            f.add_trace(go.Scattermap(lat=ys,lon=xs,mode="lines",line=dict(width=1.5,color="#607f8c"),name="Mapped roads",hoverinfo="skip"))
    if not s.empty:
        valid=s[s.aqi.notna()]
        if not valid.empty:
            text=valid.station.astype(str)+"<br>Median AQI: "+valid.aqi.map(lambda x:fmt(x,1))+"<br>Valid hours: "+valid.valid_aqi.astype(str)
            f.add_trace(go.Scattermap(lat=valid.latitude,lon=valid.longitude,mode="markers",marker=dict(size=18,color=valid.aqi,colorscale="RdYlGn_r",cmin=0,cmax=500,showscale=True,colorbar=dict(title="Median AQI",len=.8,y=.48)),text=text,hovertemplate="%{text}<extra></extra>",name="Station observations"))
        missing=s[s.aqi.isna()]
        if not missing.empty:
            f.add_trace(go.Scattermap(lat=missing.latitude,lon=missing.longitude,mode="markers",marker=dict(size=15,color="#9caaa9"),text=missing.station.astype(str)+"<br>No valid AQI in selected dates",hovertemplate="%{text}<extra></extra>",name="No observed AQI"))
    f.update_layout(map=dict(style="carto-positron",center=dict(lat=lat,lon=lon),zoom=11),height=475,margin=dict(l=0,r=65,t=30,b=0),legend=dict(orientation="h",x=.01,y=1.02,yanchor="bottom"))
    st.plotly_chart(f,width="stretch",theme=None,config={"displaylogo":False})
    st.caption("© OpenStreetMap contributors / CARTO. Points represent station observations, not a continuous pollution surface.")
daily=get("city_daily.parquet");hourly=get("city_hourly.parquet");station=get("station_hourly.parquet");summary=jget("summary.json")
if daily.empty:
    heading("Urban intelligence / setup","UrbanPulse AI","Run the data collection and preparation pipeline first. No placeholder data is shown.")
    st.code("python -m src.data.collect\npython -m src.data.prepare\nstreamlit run app/main.py");st.stop()
for d,c in [(daily,"date"),(hourly,"timestamp"),(station,"timestamp")]:d[c]=pd.to_datetime(d[c])
daily["season"]=daily.date.dt.month.map(lambda m:"Winter" if m in (12,1,2) else "Pre-monsoon" if m in (3,4,5) else "Monsoon" if m in (6,7,8,9) else "Post-monsoon")
cities=["Siliguri","Malda","Kolkata"]
st.sidebar.markdown('<div class="mark">● Environmental Intelligence</div><div class="brand">UrbanPulse<span style="color:#6bd5b2!important">.</span>AI</div><div class="mark">WEST BENGAL / RESEARCH PLATFORM</div>',unsafe_allow_html=True)
page=st.sidebar.radio("Explore",["Overview","Air Quality Intelligence","Weather Intelligence","Traffic Intelligence","Predictive Analytics","Geospatial Explorer","City Comparison","Data Sources & Methodology"],label_visibility="collapsed")
st.sidebar.markdown("---");city=st.sidebar.selectbox("Focus city",cities)
lo=daily.date.min().date();hi=daily.date.max().date()
rng=st.sidebar.date_input("Historical period",value=(lo,hi),min_value=lo,max_value=hi)
start,end=map(pd.Timestamp,rng) if isinstance(rng,(list,tuple)) and len(rng)==2 else (pd.Timestamp(lo),pd.Timestamp(hi))
st.sidebar.caption("All dates in IST. Research observations, not official city AQI.")
all_d=daily[daily.date.between(start,end)]
d=all_d[all_d.city==city];h=hourly[(hourly.city==city)&hourly.timestamp.between(start,end+pd.Timedelta(days=1)-pd.Timedelta(seconds=1))]
s=station[(station.city==city)&station.timestamp.between(start,end+pd.Timedelta(days=1)-pd.Timedelta(seconds=1))]
ss=s.groupby(["city","station_id","station","latitude","longitude"],as_index=False).agg(aqi=("aqi","median"),valid_aqi=("aqi","count"),pm25=("pm25","mean"))
if page=="Overview":
    heading("01 / CITY INTELLIGENCE","Urban environmental pulse","Pollution patterns, weather conditions and urban geography across three West Bengal cities.")
    st.markdown(f'<div class="banner"><strong>THREE CITIES · VERIFIED MONITORING STATIONS</strong> &nbsp;|&nbsp; {fmt(summary.get("station_observations",0))} cleaned station-hour records &nbsp;|&nbsp; {lo} to {hi} &nbsp;|&nbsp; Historical research data.</div>',unsafe_allow_html=True)
    last=d.dropna(subset=["aqi"]).tail(1);c=st.columns(4)
    c[0].metric(f"{city} · last daily AQI",fmt(last.aqi.iloc[0],1) if len(last) else "—");c[1].metric("Mean PM2.5",fmt(d.pm25.mean(),1)+" µg/m³");c[2].metric("Station-hours",fmt(len(s)));c[3].metric("Period",f"{len(d):,} days")
    st.caption("Daily AQI = mean of available hourly station medians (≥18 hours); not official city AQI.")
    a,b=st.columns([1.6,1])
    with a:st.subheader("Air quality trajectory");line(all_d,"date","aqi","Daily AQI mean")
    with b:
        st.subheader("City comparison");means=all_d.groupby("city",as_index=False).agg(aqi=("aqi","mean"),days=("aqi","count"));chart(px.bar(means,x="city",y="aqi",color="city",color_discrete_map=COLORS,hover_data=["days"]))
    st.subheader(f"Monitoring network / {city}");mapview(ss,city);st.subheader("Seasonal distribution");box(all_d,"aqi")
elif page=="Air Quality Intelligence":
    heading("02 / AIR QUALITY",f"{city} air quality intelligence","Measured particulate trends, source-reported AQI and separate reference-station gases.")
    c=st.columns(3);c[0].metric("Mean daily AQI",fmt(d.aqi.mean(),1));c[1].metric("PM2.5",fmt(d.pm25.mean(),1)+" µg/m³");c[2].metric("PM10",fmt(d.pm10.mean(),1)+" µg/m³")
    met=st.selectbox("Indicator",["aqi","pm25","pm10"],format_func=lambda x:{"aqi":"AQI study aggregate","pm25":"PM2.5 (µg/m³)","pm10":"PM10 (µg/m³)"}[x]);gr=st.radio("Resolution",["Daily","Hourly"],horizontal=True)
    line(d if gr=="Daily" else h,"date" if gr=="Daily" else "timestamp",met)
    a,b=st.columns(2)
    with a:st.subheader("Seasonal distribution");box(d,met)
    with b:
        st.subheader("Station differences")
        if not ss.empty:chart(px.bar(ss,x="station",y="aqi",color="city",color_discrete_map=COLORS,hover_data=["valid_aqi"]),330)
    st.subheader("OpenAQ / CPCB reference measurements")
    ref=get("reference.parquet")
    if not ref.empty:
        ref["timestamp_local"]=pd.to_datetime(ref.timestamp_local);ref=ref[(ref.city==city)&ref.timestamp_local.between(start,end+pd.Timedelta(days=1))]
    if ref.empty:st.info("No verified reference-monitor values in this city/date range; CO and O₃ are not simulated.")
    else:
        param=st.selectbox("Reference parameter",sorted(ref.parameter.unique()));r=ref[ref.parameter==param].copy();unit=st.selectbox("Source unit",sorted(r.units.dropna().unique()));r=r[r.units==unit];r["date"]=r.timestamp_local.dt.normalize();line(r.groupby(["date","city"],as_index=False).value.mean(),"date","value",f"{param.upper()} ({unit})")
    st.caption("Raw WBPCB NO₂ and SO₂ are retained with unverified source units. Reference values remain a separate station dataset.")
elif page=="Weather Intelligence":
    heading("03 / WEATHER",f"{city} weather intelligence","External temperature, relative humidity, wind and gauge-derived gridded rainfall.")
    c=st.columns(3);c[0].metric("Temperature",fmt(d.temperature.mean(),1)+" °C");c[1].metric("Relative humidity",fmt(d.humidity.mean(),1)+"%");c[2].metric("Rainfall grid-days",fmt(d.rainfall_mm.notna().sum() if "rainfall_mm" in d else 0))
    a,b=st.columns(2)
    with a:st.subheader("Temperature");line(d,"date","temperature","°C")
    with b:st.subheader("Humidity");line(d,"date","humidity","Relative humidity (%)")
    st.subheader("IMD rainfall · 1° grid estimate")
    if "rainfall_mm" in d and d.rainfall_mm.notna().any():chart(px.bar(d.dropna(subset=["rainfall_mm"]),x="date",y="rainfall_mm",color="city",color_discrete_map=COLORS))
    else:st.info("No verified rainfall grid values in selected dates.")
    st.caption("IMD 2023–2025; 2026 rainfall unavailable; nearest grid cell is not a city rain gauge.")
    st.subheader("Wind speed");line(h,"timestamp","wind_speed","m/s")
    w=h.loc[(h.wind_speed>0)&h.wind_direction.notna()].copy()
    if not w.empty:
        w["direction_bin"]=(w.wind_direction/22.5).round()*22.5%360
        rose=w.groupby("direction_bin",as_index=False).size()
        chart(px.bar_polar(rose,r="size",theta="direction_bin",labels={"size":"Valid hourly readings"}),330)
        st.caption("Wind direction shown only where positive wind speed was recorded.")
    st.subheader("Exploratory Spearman association");cols=[x for x in ["aqi","pm25","temperature","humidity","rainfall_mm"] if x in d and d[x].notna().sum()>2]
    if len(cols)>1:chart(px.imshow(d[cols].corr(method="spearman"),zmin=-1,zmax=1,color_continuous_scale="RdBu_r",text_auto=".2f"),340)
    st.caption("Association is descriptive, not causal.")
elif page=="Traffic Intelligence":
    heading("04 / INFRASTRUCTURE",f"{city} road network intelligence","Actual mapped roads and infrastructure density, separate from measured traffic.")
    st.warning("No verified traffic volume, congestion or speed series. Road density is mapped infrastructure, not traffic volume.")
    road=get("road_metrics.csv")
    if not road.empty:
        rr=road[road.city==city]
        if not rr.empty:
            q=rr.iloc[0];c=st.columns(3);c[0].metric("Mapped road length",fmt(q.mapped_road_km,1)+" km");c[1].metric("Study area",fmt(q.study_area_km2,1)+" km²");c[2].metric("Road density",fmt(q.density_km_per_km2,2)+" km/km²")
        chart(px.bar(road,x="city",y="density_km_per_km2",color="city",color_discrete_map=COLORS))
    else:st.info("Road geometry not yet available.")
    mapview(ss,city,True,st.checkbox("Include residential and unclassified roads"))
elif page=="Predictive Analytics":
    heading("05 / MACHINE LEARNING",f"{city} predictive analytics","Chronological model evaluation and clearly labelled forecasts from the last verified observation.")
    scores=get("model_metrics.csv");future=get("forecasts.parquet");back=get("backtest_predictions.parquet")
    gran=st.radio("Forecast window",["hourly","daily"],format_func=lambda x:"24-hour AQI" if x=="hourly" else "7-day AQI",horizontal=True)
    m=scores[(scores.city==city)&(scores.granularity==gran)] if not scores.empty else pd.DataFrame()
    if m.empty:st.info("Models for this city and horizon are not trained yet. Run the forecast pipeline.")
    else:
        hold=m[m.split=="holdout"];selected=hold[hold.selected_on_validation.astype(str).str.lower().isin(["true","1"])]
        if not selected.empty:
            q=selected.iloc[0];c=st.columns(4);c[0].metric("Selected on validation",q.model);c[1].metric("Holdout MAE",fmt(q.mae,2));c[2].metric("Holdout RMSE",fmt(q.rmse,2));c[3].metric("Holdout R²",fmt(q.r2,3))
        st.subheader("Independent holdout comparison")
        if not hold.empty:chart(px.bar(hold.sort_values("mae"),x="model",y="mae",color="model",color_discrete_sequence=["#168d80","#5aa4a0","#496bd1","#d97843","#8a779c","#94a2a5"],text_auto=".1f"),330)
        st.dataframe(m[["split","model","mae","rmse","r2","evaluation_origins","n_comparisons","selected_on_validation"]].sort_values(["split","mae"]),hide_index=True,width="stretch")
        if not future.empty:
            f=future[(future.city==city)&(future.granularity==gran)].sort_values("timestamp")
            if not f.empty:
                st.subheader("Forecast from latest observation")
                origin=pd.Timestamp(f.origin.iloc[0]);st.info(f"Prediction origin: {origin:%Y-%m-%d %H:%M} IST. Model outputs, not actual readings.")
                hist=(hourly.loc[hourly.city==city,["timestamp","aqi"]].rename(columns={"timestamp":"date"}) if gran=="hourly" else daily[daily.city==city]).sort_values("date").tail(72 if gran=="hourly" else 28)
                fig=go.Figure();fig.add_trace(go.Scatter(x=hist.date,y=hist.aqi,name="Historical study statistic",line=dict(color="#168d80",width=2)))
                if f.empirical_low.notna().any():
                    fig.add_trace(go.Scatter(x=f.timestamp,y=f.empirical_low,line=dict(width=0),showlegend=False,hoverinfo="skip"))
                    fig.add_trace(go.Scatter(x=f.timestamp,y=f.empirical_high,line=dict(width=0),fill="tonexty",fillcolor="rgba(217,120,67,.16)",name="Empirical residual band"))
                fig.add_trace(go.Scatter(x=f.timestamp,y=f.predicted_aqi,name=f'{f.model.iloc[0]} forecast',line=dict(color="#d97843",width=3,dash="dash"),mode="lines+markers"));chart(fig)
                st.caption("Empirical 10th–90th percentile validation residual band; not a calibrated confidence interval.")
        if not back.empty:
            b=back[(back.city==city)&(back.granularity==gran)&(back.split=="holdout")]
            if not b.empty:
                st.subheader("Actual vs predicted · holdout rolling origin");chosen=st.selectbox("Inspect model",sorted(b.model.unique()))
                p=b[b.model==chosen];origin=st.selectbox("Origin",sorted(p.origin.unique()),format_func=lambda x:str(pd.Timestamp(x)));p=p[p.origin==origin]
                fig=go.Figure()
                for name,col,color in [("Actual","actual","#168d80"),("Predicted","predicted","#d97843")]:fig.add_trace(go.Scatter(x=p.timestamp,y=p[col],name=name,mode="lines+markers",line=dict(color=color)))
                chart(fig,330)
        st.caption("Selection uses validation MAE only; the later holdout is evaluated separately; missing targets are not imputed.")
    st.subheader("Clustering and anomaly detection")
    pat=get("patterns.parquet")
    if not pat.empty:
        pat=pat[pat.city==city].merge(d[["city","date","aqi","temperature","humidity"]],on=["city","date"])
        if not pat.empty:
            cl=st.selectbox("Clustering algorithm",["kmeans_cluster","dbscan_cluster"],format_func=lambda x:"K-Means" if x=="kmeans_cluster" else "DBSCAN");pat[cl]=pat[cl].astype(str)
            chart(px.scatter(pat,x="temperature",y="aqi",color=cl,hover_data=["date","humidity"]),340)
            flags=pat[pat.anomaly];st.metric("Isolation Forest unusual days",len(flags));st.dataframe(flags[["date","aqi","temperature","humidity","anomaly_score"]].sort_values("anomaly_score",ascending=False).head(20),hide_index=True,width="stretch")
        else:st.info("No cluster records in this date range.")
elif page=="Geospatial Explorer":
    heading("06 / GEOINTELLIGENCE",f"{city} geospatial explorer","Verified station coordinates, spatial differences and mapped roads.")
    mapview(ss,city,st.toggle("Overlay major roads",value=True))
    st.subheader("Observed station differences");st.dataframe(ss[["station","latitude","longitude","aqi","pm25","valid_aqi"]].sort_values("aqi",ascending=False),hide_index=True,width="stretch")
    st.caption("Higher station medians indicate candidates for research, not verified emission or traffic hotspots.")
elif page=="City Comparison":
    heading("07 / CITY COMPARISON","One region. Three urban profiles.","Compare the same period with a common methodology and explicit data coverage.")
    opts={"aqi":"AQI study mean","pm25":"PM2.5 (µg/m³)","pm10":"PM10 (µg/m³)","temperature":"Temperature (°C)","humidity":"Humidity (%)","rainfall_mm":"IMD rainfall (mm)"}
    met=st.selectbox("Compare indicator",[k for k in opts if k in all_d],format_func=opts.get)
    line(all_d,"date",met,opts[met]);c=st.columns(3)
    for slot,ci in zip(c,cities):
        x=all_d[all_d.city==ci];slot.metric(ci,fmt(x[met].mean(),1),help=f"{x[met].notna().sum()} valid days")
    st.subheader("Seasonal differences");box(all_d,met);st.dataframe(all_d.groupby("city")[met].agg(["mean","median","std","count"]).reset_index(),hide_index=True,width="stretch")
    st.caption("Station coverage and instrument differences affect comparisons; rainfall values are grid-derived.")
else:
    heading("08 / TRANSPARENCY","Data sources & methodology","Every source, data gap and modeling decision is documented. No synthetic production observations.")
    st.subheader("Station coverage and quality");q=get("station_quality.csv")
    if not q.empty:st.dataframe(q[["city","station","raw_rows","clean_rows","duplicates","missing_hours","aqi_valid","aqi_coverage","first","last"]],hide_index=True,width="stretch")
    st.json(summary,expanded=False)
    for filename in ["DATA_SOURCES.md","METHODOLOGY.md","MODEL_EVALUATION.md"]:
        p=ROOT/"docs"/filename
        with st.expander(filename,expanded=filename=="DATA_SOURCES.md"):
            if p.exists():st.markdown(p.read_text(encoding="utf-8"))
    mf=OUT/"source_manifest.json"
    if mf.exists():st.download_button("Download provenance manifest",mf.read_bytes(),"source_manifest.json","application/json")
    if not q.empty:st.download_button("Download data-quality report",q.to_csv(index=False),"station_quality.csv","text/csv")
st.markdown("---");st.caption("URBANPULSE AI / Open environmental research · Reproducible data and models · Not an official pollution or traffic advisory")
