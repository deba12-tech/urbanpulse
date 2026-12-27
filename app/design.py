"""UrbanPulse presentation primitives. All visual inputs are acquired or derived data."""
from __future__ import annotations
from pathlib import Path
from html import escape
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.data.collect import CENTERS

HERE=Path(__file__).resolve().parent
PAPER="#fcfcf7"; INK="#202a24"; MUTED="#58645a"; GRID="#dce2d8"
FOREST="#275c45"; TERRACOTTA="#a64d34"; SLATE="#496675"; OCHRE="#a77a3c"
COLORS={"Siliguri":"#275c45","Malda":"#a64d34","Kolkata":"#496675"}
PALETTE=[FOREST,TERRACOTTA,SLATE,OCHRE,"#778d75","#74685a"]
AQI_SCALE=[[0,"#d5e6d4"],[.25,"#8ba98a"],[.5,"#c6b06c"],[.75,"#be7049"],[1,"#883b33"]]
SEASONS=["Winter","Pre-monsoon","Monsoon","Post-monsoon"]
LABELS={"aqi":"Study AQI","pm25":"PM2.5 (µg/m³)","pm10":"PM10 (µg/m³)","temperature":"Temperature (°C)","humidity":"Relative humidity (%)","rainfall_mm":"Grid rainfall (mm)","wind_speed":"Wind speed (m/s)"}
def init_style():
    st.markdown("<style>"+(HERE/"styles.css").read_text(encoding="utf-8")+"</style>",unsafe_allow_html=True)
def fmt(v,d=0):return "—" if pd.isna(v) else f"{v:,.{d}f}"
def brand():
    svg=(HERE/"assets"/"urbanpulse.svg").read_text(encoding="utf-8").replace("<svg ","<svg class=\"up-brand-mark\" ",1)
    st.sidebar.markdown('<div class="up-brand">'+svg+'<div><div class="up-brand-word">UrbanPulse<span>AI</span></div><div class="up-brand-sub">Environmental field atlas</div></div></div><div class="up-rail-label">Workspace / 08 views</div>',unsafe_allow_html=True)
def sidebar_label(text):st.sidebar.markdown(f'<div class="up-rail-label">{escape(text)}</div>',unsafe_allow_html=True)
def sidebar_scope(lo,hi):
    st.sidebar.markdown(f'<div class="up-scope"><strong>Archived study · IST</strong>{lo:%d %b %Y} — {hi:%d %b %Y}<br>Research observations, not official city AQI.</div>',unsafe_allow_html=True)
def heading(index,title,desc,city=None,start=None,end=None):
    scope=f"{city} / {start:%d %b %Y} – {end:%d %b %Y}" if city is not None and start is not None and end is not None else "West Bengal / research workspace"
    st.markdown(f'<div class="up-context"><span>UrbanPulse AI / {escape(index)}</span><span class="up-date">{escape(scope)}</span></div><h1 class="up-h1">{escape(title)}</h1><p class="up-subtitle">{escape(desc)}</p>',unsafe_allow_html=True)
def evidence(tag,*parts):
    body='<span class="up-divider">/</span>'.join(f'<span>{escape(str(v))}</span>' for v in parts)
    st.markdown(f'<div class="up-evidence"><span class="up-tag">{escape(tag)}</span>{body}</div>',unsafe_allow_html=True)
def section(index,title,desc=None):
    st.markdown(f'<div class="up-section"><div class="up-section-label">{escape(index)}</div><h2>{escape(title)}</h2>{("<p>"+escape(desc)+"</p>") if desc else ""}</div>',unsafe_allow_html=True)
def note(title,body,kind=""):
    st.markdown(f'<div class="up-note {escape(kind)}" role="status"><strong>{escape(title)}</strong><span>{escape(body)}</span></div>',unsafe_allow_html=True)
def empty(body="No verified values in this selection."):note("No observations",body,"empty")
def metrics(key,entries):
    """Native metrics retain accessibility while rendered as one ruled register."""
    with st.container(key=f"metrics_{key}"):
        columns=st.columns(len(entries),gap="small")
        for slot,entry in zip(columns,entries):
            label,value,*extra=entry
            slot.metric(label,value,help=extra[0] if extra else None)
def chart(fig,height=350,*,hovermode="closest",axes=True,margin=None,key=None,showlegend=None):
    margins=margin or dict(l=48,r=22,t=55 if showlegend is not False else 24,b=40)
    settings=dict(template="plotly_white",colorway=PALETTE,paper_bgcolor=PAPER,plot_bgcolor=PAPER,
                  font=dict(color=INK,family="Segoe UI, Arial, sans-serif",size=12),
                  height=height,margin=margins,hovermode=hovermode,
                  legend=dict(orientation="h",x=0,y=1.04,yanchor="bottom",title_text="",traceorder="normal",font=dict(size=11.5)),
                  hoverlabel=dict(bgcolor="#23392b",bordercolor="#23392b",font=dict(color="#f7f7ef",size=12)),
                  uirevision="urbanpulse-chart")
    if showlegend is not None:settings["showlegend"]=showlegend
    fig.update_layout(**settings)
    if axes:
        fig.update_xaxes(showgrid=False,showline=True,linecolor="#c7d0c6",ticks="outside",ticklen=3,
                         tickcolor="#b6c4b7",tickfont=dict(size=11.5,color=MUTED),title_font=dict(size=12,color=MUTED),automargin=True)
        fig.update_yaxes(gridcolor=GRID,zeroline=False,showline=False,tickfont=dict(size=11.5,color=MUTED),
                         title_font=dict(size=12,color=MUTED),automargin=True)
    st.plotly_chart(fig,width="stretch",theme=None,key=key,config={"displaylogo":False,"responsive":True,"displayModeBar":"hover"})
def _line_group(g,x,y):
    part=g[[x,y]].sort_values(x)
    # Plot-only regular time index makes truly missing timestamp intervals visible.
    # Never fill absent observations or alter the source frame.
    if x in ("date","timestamp") and not part[x].duplicated().any() and pd.api.types.is_datetime64_any_dtype(part[x]):
        part=part.set_index(x).asfreq("h" if x=="timestamp" else "D").reset_index()
    return part
def line(d,x,y,lab=None,height=350,key=None,color=None):
    if d.empty or y not in d or not d[y].notna().any():empty();return
    lab=lab or LABELS.get(y,y)
    fig=go.Figure()
    groups=d.groupby("city",sort=False) if "city" in d else [("Observed",d)]
    groups=list(groups)
    groups.sort(key=lambda item:list(COLORS).index(item[0]) if item[0] in COLORS else len(COLORS))
    hoverfmt="%d %b %Y %H:%M" if x=="timestamp" else "%d %b %Y"
    for name,g in groups:
        part=_line_group(g,x,y)
        fig.add_trace(go.Scatter(x=part[x],y=part[y],name=str(name),mode="lines",
            line=dict(color=color or COLORS.get(name,FOREST),width=1.85),
            connectgaps=False,hovertemplate="%{x|"+hoverfmt+"}<br>"+escape(lab)+": %{y:,.2f}<extra>"+escape(str(name))+"</extra>"))
    fig.update_layout(xaxis_title=None,yaxis_title=lab)
    fig.update_xaxes(tickformat="%b %Y" if x=="date" and (d[x].max()-d[x].min())>pd.Timedelta(days=100) else "%d %b" if x=="date" else None,hoverformat=hoverfmt)
    chart(fig,height,hovermode="x unified" if len(groups)>1 else "closest",key=key,showlegend=len(groups)>1)
def box(d,y,height=320,key=None):
    if d.empty or y not in d or not d[y].notna().any():empty();return
    lab=LABELS.get(y,y)
    fig=px.box(d,x="season",y=y,color="city",color_discrete_map=COLORS,
        category_orders={"season":SEASONS,"city":list(COLORS)},labels={"season":"","city":"City",y:lab})
    fig.update_traces(marker=dict(size=3,opacity=.65),line=dict(width=1.4))
    fig.update_layout(boxmode="group")
    chart(fig,height,key=key,showlegend=d.city.nunique()>1)
def _short(name,n=19):return name if len(name)<=n else name[:n-1]+"…"
def bars(d,category,value,label,*,height=300,key=None,decimals=1,category_color="city",selected_col=None,sort=False,display_col=None,suffix="",left_margin=85):
    if d.empty or value not in d or not d[value].notna().any():empty();return
    x=d[d[value].notna()].copy()
    if sort:x=x.sort_values(value)
    cats=x[category].astype(str).tolist()
    if selected_col is not None:
        chosen=x[selected_col].astype(str).str.lower().isin(["true","1"]).to_numpy()
        colors=[FOREST if sel else OCHRE if cat=="Persistence" else "#aeb9ad" for cat,sel in zip(cats,chosen)]
    else:
        colors=[COLORS.get(c,FOREST) for c in x[category_color]] if category_color in x else [FOREST]*len(x)
    v=x[value].to_numpy()
    text=[fmt(n,decimals)+suffix for n in v]
    fig=go.Figure(go.Bar(x=v,y=cats,orientation="h",marker=dict(color=colors,line=dict(width=0)),
        text=text,textposition="outside",textfont=dict(color=INK,size=11),cliponaxis=False,
        customdata=np.array(cats,dtype=object).reshape(-1,1),
        hovertemplate="%{customdata[0]}<br>"+escape(label)+": %{x:,."+str(decimals)+"f}<extra></extra>"))
    fig.update_layout(xaxis_title=label,yaxis_title=None,bargap=.38)
    fig.update_yaxes(autorange="reversed",tickmode="array",tickvals=cats,ticktext=x[display_col].astype(str).tolist() if display_col and display_col in x else [_short(k,24) for k in cats],showgrid=False)
    if np.nanmin(v)>=0:fig.update_xaxes(range=[0,max(float(np.nanmax(v))*1.20,1)],showgrid=True,gridcolor=GRID)
    chart(fig,height,margin=dict(l=left_margin,r=34,t=14,b=41),key=key,showlegend=False)
def data_table(d,config=None,height=None,key=None):
    kwargs=dict(hide_index=True,width="stretch",column_config=config or {},key=key)
    if height is not None:kwargs["height"]=height
    st.dataframe(d,**kwargs)
def _road_coords(path,all_roads):
    g=json.loads(path.read_text(encoding="utf-8"));xs=[];ys=[]
    major={"motorway","trunk","primary","secondary","tertiary"}
    for fe in g["features"]:
        if not all_roads and fe["properties"].get("highway") not in major:continue
        geom=fe.get("geometry") or {};coords=geom.get("coordinates",[])
        paths=[coords] if geom.get("type")=="LineString" else coords if geom.get("type")=="MultiLineString" else []
        for part in paths:
            for pt in part:
                if len(pt)>=2:xs.append(pt[0]);ys.append(pt[1])
            xs.append(None);ys.append(None)
    return xs,ys
def map_view(s,city,out,*,roads=False,all_roads=False,selected=None,height=420,key=None):
    lat,lon=CENTERS[city];zoom=11
    f=go.Figure()
    paths_drawn=False
    if roads:
        path=out/"roads"/f"{city}.geojson"
        if path.exists():
            xs,ys=_road_coords(path,all_roads)
            if xs:
                paths_drawn=True
                f.add_trace(go.Scattermap(lat=ys,lon=xs,mode="lines",line=dict(width=1.25 if all_roads else 1.8,color="#75867a"),name="Mapped roads",hoverinfo="skip",showlegend=False))
    if not s.empty:
        chosen=s[s.station_id.astype(str)==str(selected)] if selected is not None else s.iloc[:0]
        if not chosen.empty:
            lat=float(chosen.latitude.iloc[0]);lon=float(chosen.longitude.iloc[0]);zoom=12.15
            f.add_trace(go.Scattermap(lat=chosen.latitude,lon=chosen.longitude,mode="markers",
                marker=dict(size=30,color="#274a39"),hoverinfo="skip",showlegend=False,name="Focused station halo"))
        valid=s[s.aqi.notna()]
        if not valid.empty:
            f.add_trace(go.Scattermap(lat=valid.latitude,lon=valid.longitude,mode="markers",
                marker=dict(size=20,color="#344c3e"),hoverinfo="skip",showlegend=False))
            custom=np.column_stack([valid.station.astype(str).map(escape),valid.aqi.map(lambda v:fmt(v,1)),valid.valid_aqi.map(lambda v:fmt(v)),valid.latitude.map(lambda v:f"{v:.4f}"),valid.longitude.map(lambda v:f"{v:.4f}")])
            size=np.where(valid.station_id.astype(str)==str(selected),18,15) if selected is not None else 15
            f.add_trace(go.Scattermap(lat=valid.latitude,lon=valid.longitude,mode="markers",
                marker=dict(size=size,color=valid.aqi,colorscale=AQI_SCALE,cmin=0,cmax=500,showscale=False),
                customdata=custom,hovertemplate="<b>%{customdata[0]}</b><br>Median study AQI %{customdata[1]}<br>Valid AQI hours: %{customdata[2]}<br>%{customdata[3]}° N, %{customdata[4]}° E<extra></extra>",showlegend=False,name="Station observations"))
        missing=s[s.aqi.isna()]
        if not missing.empty:
            f.add_trace(go.Scattermap(lat=missing.latitude,lon=missing.longitude,mode="markers",marker=dict(size=15,color="#a1aaa0"),
                text=missing.station.astype(str),hovertemplate="%{text}<br>No observed AQI in selected dates<extra></extra>",showlegend=False,name="No observed AQI"))
    f.update_layout(map=dict(style="carto-positron",center=dict(lat=lat,lon=lon),zoom=zoom),
        height=height,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor=PAPER,
        hoverlabel=dict(bgcolor="#23392b",font=dict(color="#f7f7ef",size=12)),
        showlegend=False,uirevision=f"map-{city}-{selected}-{roads}-{all_roads}")
    st.plotly_chart(f,width="stretch",theme=None,key=key,config={"displaylogo":False,"responsive":True,"scrollZoom":True})
    road='<span class="up-key"><i class="up-road"></i>Mapped major roads</span>' if paths_drawn and not all_roads else '<span class="up-key"><i class="up-road"></i>Mapped roads</span>' if paths_drawn else ""
    st.markdown('<div class="up-map-legend" role="img" aria-label="Map legend. Continuous median study AQI scale 0 to 500, gray means unavailable, ring indicates selected station."><span class="up-legend-heading">Median study AQI</span><span class="up-ramp">0 <i class="up-ramp-bar"></i> 500</span><span class="up-key"><i></i>No AQI</span><span class="up-key"><i class="up-ring"></i>Focused</span>'+road+'</div>',unsafe_allow_html=True)
    st.caption("© OpenStreetMap contributors / CARTO • WGS84 station coordinates • observed points, not a continuous pollution surface.")
    if roads and not paths_drawn:note("Road layer unavailable","No verified road geometry for this selection; no substitute geography is used.","empty")
def station_focus(s,city,key):
    if s.empty:empty("No monitoring station rows within the selected dates.");return None
    ids=[str(v) for v in s.station_id]
    names={str(row.station_id):str(row.station) for _,row in s.iterrows()}
    selected=st.selectbox("Focus station",[None]+ids,format_func=lambda a:"All monitored sites" if a is None else names[a],key=f"station_{key}_{city}")
    if selected is not None:
        row=s.loc[s.station_id.astype(str)==str(selected)].iloc[0]
        st.markdown(f'<div class="up-station-record">FOCUSED STATION<strong>{escape(str(row.station))}</strong><div class="up-station-aqi">{escape(fmt(row.aqi,1))}</div>Median study AQI<div class="up-station-meta">{fmt(row.valid_aqi)} valid AQI hours<br>PM2.5 mean {fmt(row.pm25,1)} µg/m³<br>{float(row.latitude):.4f}° N · {float(row.longitude):.4f}° E</div></div>',unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="up-station-record">MONITORING NETWORK<strong>{len(s)} observed sites</strong><div class="up-station-meta">Select a station to focus its location and inspect valid observations.</div></div>',unsafe_allow_html=True)
    return selected
def station_inventory(s):
    if s.empty:return
    # Full names are retained here and in map hover; chart-only tick labels may be shortened.
    lines=[]
    for _,r in s.iterrows():
        lines.append(f'<div style="border-top:1px solid #d0d9cc;padding:9px 0;display:flex;justify-content:space-between;gap:9px;align-items:baseline"><div style="min-width:0;font-size:13px;font-weight:600;color:#2e4938;line-height:1.3">{escape(str(r.station))}<div style="font-size:11.5px;font-weight:400;color:#526257;margin-top:4px">{fmt(r.valid_aqi)} valid AQI hours</div></div><span style="font-size:19px;font-weight:650;color:#275c45;font-variant-numeric:tabular-nums">{fmt(r.aqi,1)}</span></div>')
    st.markdown('<div aria-label="Observed station medians">'+''.join(lines)+'</div>',unsafe_allow_html=True)
def footer():
    st.markdown('<div class="up-footer">UrbanPulse AI / Environmental intelligence &nbsp;·&nbsp; Reproducible archived research &nbsp;·&nbsp; Not an official pollution or traffic advisory</div>',unsafe_allow_html=True)
