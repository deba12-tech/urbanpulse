"""Validate acquired data, preserve provenance, and produce analytical tables."""
from __future__ import annotations
import argparse,gzip,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.io import netcdf_file
from src.data.collect import ROOT,RAW,CENTERS
OUT=ROOT/"data"/"processed"
NUMERIC={"AQI":"aqi","pm25_avg":"pm25","pm10_avg":"pm10","no2_avg":"no2_source","so2_avg":"so2_source","ext_temp_avg":"temperature","ext_humi_avg":"humidity","wind_speed_avg":"wind_speed"}
BOUNDS={"aqi":(0,500),"pm25":(0,2000),"pm10":(0,3000),"no2_source":(0,10000),"so2_source":(0,10000),"temperature":(-20,60),"humidity":(0,100),"wind_speed":(0,100)}
DIRS={v:i*22.5 for i,v in enumerate(["N","NNE","NE","ENE","E","ESE","SE","SSE","S","SSW","SW","WSW","W","WNW","NW","NNW"])}
def parse_direction(value):
    if pd.isna(value):return np.nan
    try:
        v=float(value);return v if 0<=v<=360 else np.nan
    except (TypeError,ValueError):
        return DIRS.get(str(value).strip().replace("(due)","").strip().upper(),np.nan)
def clean_wbpcb(raw,station,source_file):
    """Return standardized station-level observations. Keep invalid values as NA."""
    d=pd.DataFrame(raw)
    if d.empty:return d,{}
    out=pd.DataFrame(index=d.index)
    out["city"]=station["city"]; out["station_id"]=int(station["id"]);out["station"]=station["location"].strip()
    out["latitude"]=float(station["lat"]);out["longitude"]=float(station["long"])
    date=pd.to_datetime(d.get("date"),errors="coerce")
    hour=pd.to_numeric(d.get("hour"),errors="coerce")
    valid=hour.between(0,23)&(hour%1==0)&date.notna()
    out["timestamp"]=date+pd.to_timedelta(hour.where(valid),unit="h")
    invalid={}
    for old,new in NUMERIC.items():
        col=pd.to_numeric(d[old],errors="coerce") if old in d else pd.Series(np.nan,index=d.index)
        lo,hi=BOUNDS[new];flag=col.notna()&~col.between(lo,hi)
        invalid[new]=int(flag.sum());out[new]=col.mask(flag)
    out["wind_direction"]=d["wind_direction_avg"].map(parse_direction) if "wind_direction_avg" in d else np.nan
    out["source_created_utc"]=pd.to_datetime(d.get("created_at"),errors="coerce",utc=True)
    out["source_updated_utc"]=pd.to_datetime(d.get("updated_at"),errors="coerce",utc=True)
    out["source_record_id"]=d.get("id")
    out["source"]="WBPCB calibrated sensor network"
    out["source_file"]=source_file
    invalid["invalid_timestamp"]=int((~valid).sum())
    return out.loc[valid],invalid
def station_data():
    registry=RAW/"wbpcb"/"stations.json"
    if not registry.exists():raise FileNotFoundError("Run the collector first; verified WBPCB registry missing.")
    stations=json.loads(registry.read_text(encoding="utf-8"));frames=[];quality=[]
    for s in stations:
        city=s["city"];sid=s["id"]
        files=sorted((RAW/"wbpcb"/city/str(sid)).glob("*.json.gz"))
        if not files:continue
        chunks=[];invalid={};rawrows=0
        for f in files:
            obj=json.loads(gzip.decompress(f.read_bytes()));rawrows+=len(obj["data"])
            if not obj["data"]:continue
            d,q=clean_wbpcb(obj["data"],s,str(f.relative_to(ROOT)))
            chunks.append(d)
            for k,v in q.items():invalid[k]=invalid.get(k,0)+v
        if not chunks:continue
        df=pd.concat(chunks,ignore_index=True)
        before=len(df)
        df=df.sort_values(["timestamp","source_updated_utc"],na_position="first").drop_duplicates(["station_id","timestamp"],keep="last")
        expected=int((df.timestamp.max()-df.timestamp.min()).total_seconds()/3600)+1
        report={"city":city,"station_id":sid,"station":s["location"],"raw_rows":rawrows,"clean_rows":len(df),"duplicates":before-len(df),"first":str(df.timestamp.min()),"last":str(df.timestamp.max()),"expected_hours_in_span":expected,"missing_hours":expected-len(df),"aqi_valid":int(df.aqi.notna().sum()),"aqi_coverage":float(df.aqi.notna().sum()/expected)}
        for k in NUMERIC.values():
            report["missing_"+k]=int(df[k].isna().sum());report["invalid_"+k]=invalid.get(k,0)
        report["invalid_timestamp"]=invalid.get("invalid_timestamp",0)
        quality.append(report);frames.append(df)
    if not frames:raise ValueError("No verified WBPCB observations were downloaded.")
    return pd.concat(frames,ignore_index=True).sort_values(["city","timestamp","station_id"]),pd.DataFrame(quality)
def aggregates(df):
    cols=list(NUMERIC.values())
    # Each station has one value per hour. Median across stations is a study statistic, not official AQI.
    grouped=df.groupby(["city","timestamp"],sort=True)
    hourly=grouped[cols].median().reset_index()
    counts=grouped.aqi.count().rename("stations_reporting").reset_index()
    hourly=hourly.merge(counts,on=["city","timestamp"])
    # Wind direction is a circular variable; average sin/cos rather than degrees.
    radians=np.deg2rad(df.wind_direction.where(df.wind_speed.gt(0)))
    circular=df.assign(wind_sin=np.sin(radians),wind_cos=np.cos(radians)).groupby(["city","timestamp"])[["wind_sin","wind_cos"]].mean()
    circular["wind_direction"]=(np.rad2deg(np.arctan2(circular.wind_sin,circular.wind_cos))+360)%360
    hourly=hourly.merge(circular[["wind_direction"]].reset_index(),on=["city","timestamp"])
    hourly["date"]=hourly.timestamp.dt.normalize()
    # Daily means only when at least 18 hourly city medians for that parameter are available.
    dgroup=hourly.groupby(["city","date"],sort=True)
    daily=dgroup[cols].mean()
    nonmissing=dgroup[cols].count()
    daily=daily.where(nonmissing>=18)
    daily=daily.join(dgroup.aqi.count().rename("aqi_hours")).join(dgroup.stations_reporting.mean().rename("mean_stations_reporting")).reset_index()
    return hourly,daily
def rainfall():
    rows=[]
    for path in sorted((RAW/"imd").glob("*.nc")):
        with netcdf_file(path,mmap=False) as ds:
            lat=ds.variables["LATITUDE"].data;lon=ds.variables["LONGITUDE"].data
            times=ds.variables["TIME"].data
            dates=pd.to_datetime(times,unit="D",origin=pd.Timestamp("1900-12-31"))
            vals=ds.variables["RAINFALL"].data
            for city,(clat,clon) in CENTERS.items():
                i=int(np.abs(lat-clat).argmin());j=int(np.abs(lon-clon).argmin())
                v=np.asarray(vals[:,i,j],dtype=float);v[v<0]=np.nan
                rows.append(pd.DataFrame({"city":city,"date":dates.normalize(),"rainfall_mm":v,"grid_latitude":float(lat[i]),"grid_longitude":float(lon[j]),"rainfall_kind":"IMD 1 degree gauge-derived gridded estimate","rainfall_source_file":str(path.relative_to(ROOT))}))
    return pd.concat(rows,ignore_index=True) if rows else pd.DataFrame()
def reference():
    frames=[]
    for f in sorted((RAW/"openaq").glob("*/*/*.csv.gz")):
        d=pd.read_csv(f)
        needed={"location_id","sensors_id","location","datetime","lat","lon","parameter","units","value"}
        if not needed.issubset(d.columns):print("SKIPPED unrecognized OpenAQ schema",f.name);continue
        d["city"]=f.parent.parent.name;d["timestamp_utc"]=pd.to_datetime(d["datetime"],utc=True,errors="coerce")
        d["timestamp_local"]=d.timestamp_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
        d["value"]=pd.to_numeric(d.value,errors="coerce").where(lambda x:x>=0)
        d["source_file"]=str(f.relative_to(ROOT));d["source"]="OpenAQ / CPCB"
        frames.append(d)
    return pd.concat(frames,ignore_index=True).drop_duplicates(["location_id","sensors_id","timestamp_utc","parameter"]).sort_values("timestamp_utc") if frames else pd.DataFrame()
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    d,q=station_data();hourly,daily=aggregates(d);r=rainfall();ref=reference()
    if not r.empty:
        daily=daily.merge(r,on=["city","date"],how="left")
        r.to_parquet(OUT/"rainfall.parquet",index=False)
    if not ref.empty:ref.to_parquet(OUT/"reference.parquet",index=False)
    d.to_parquet(OUT/"station_hourly.parquet",index=False)
    hourly.to_parquet(OUT/"city_hourly.parquet",index=False)
    daily.to_parquet(OUT/"city_daily.parquet",index=False)
    q.to_csv(OUT/"station_quality.csv",index=False)
    manifest=[]
    for p in RAW.rglob("*.meta.json"):
        try:manifest.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError,ValueError):pass
    (OUT/"source_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    summary={"station_observations":len(d),"hourly_city_aggregates":len(hourly),"daily_city_aggregates":len(daily),"stations":int(d.station_id.nunique()),"first_date":str(d.timestamp.min()),"last_date":str(d.timestamp.max()),"reference_measurements":len(ref),"rainfall_rows":len(r),"city_counts":d.groupby("city").size().to_dict(),"valid_aqi":int(d.aqi.notna().sum()),"source_files":len(manifest)}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary,indent=2))
    print(q[["city","station","clean_rows","aqi_coverage","first","last"]].to_string(index=False))
if __name__=="__main__":main()
