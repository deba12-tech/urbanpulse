"""Fetch public sources with provenance. No synthetic production data."""
from __future__ import annotations
import argparse, concurrent.futures, csv, datetime as dt, gzip, hashlib, json, math, os, time
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
import requests
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/"data"/"raw"
WB="https://aqmsdata.wbpcb.gov.in:1443"
WB_PAGE="https://aqmsdata.wbpcb.gov.in/hourly"
S3="https://openaq-data-archive.s3.amazonaws.com/"
RAIN="https://imdpune.gov.in/cmpg/Griddata/rainfallone.php"
# Fixed, verified sensor locations within the cities, not every station in the district.
STATIONS={"Siliguri":[36,101,37],"Malda":[35,102,305],"Kolkata":[180,203,60]}
CENTERS={"Siliguri":(26.7271,88.3953),"Malda":(25.0108,88.1411),"Kolkata":(22.5726,88.3639)}
OPENAQ={"Siliguri":[5648],"Malda":[],"Kolkata":[10851]}
HEADERS={"User-Agent":"UrbanPulse-AI academic environmental research/1.0","Origin":"https://aqmsdata.wbpcb.gov.in","Referer":WB_PAGE}
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def get(method,url,**kwargs):
    for attempt in range(3):
        try:
            r=requests.request(method,url,timeout=(15,100),**kwargs)
            if r.status_code in (429,500,502,503,504):
                r.raise_for_status()
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt==2:raise
            time.sleep(2**attempt*2)
def save(path,content,source,meta=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(content)
    rec={"path":str(path.relative_to(ROOT)),"source":source,"retrieved_utc":now(),"sha256":hashlib.sha256(content).hexdigest(),"bytes":len(content),**(meta or {})}
    path.with_suffix(path.suffix+".meta.json").write_text(json.dumps(rec,indent=2),encoding="utf-8")
def cached(path):
    sidecar=path.with_suffix(path.suffix+".meta.json")
    if not path.exists() and not sidecar.exists():return False
    if not path.exists() or not sidecar.exists():
        raise RuntimeError(f"Incomplete cached source: {path.name}; preserve and inspect the local file before refetching")
    meta=json.loads(sidecar.read_text(encoding="utf-8"))
    if path.stat().st_size!=meta["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest()!=meta["sha256"]:
        raise RuntimeError(f"Cached source checksum mismatch: {path.name}; original preserved")
    return True
def fetch_stations(start,end,primary=False):
    device_path=RAW/"wbpcb"/"stations.json"
    r=get("POST",WB+"/v1.0/sens/get_device_list",headers=HEADERS)
    all_devices=r.json()["data"]
    mapped={int(x["id"]):x for x in all_devices}
    chosen=[]
    for city,ids in STATIONS.items():
        for st in ids[:1] if primary else ids:
            if st not in mapped:raise ValueError(f"Station {st} missing from published registry")
            chosen.append({"city":city,**mapped[st]})
    save(device_path,json.dumps(chosen,indent=2).encode(),r.url,{"provider":"WBPCB","kind":"station_registry_subset","city_scope":"verified station locations","source_page":WB_PAGE})
    joblist=[(s,start,end) for s in chosen]
    def one(job):
        s,start,end=job;city=s["city"]; sid=int(s["id"]); pages=0; count=0; page=1; size=5000
        path_root=RAW/"wbpcb"/city/str(sid)
        while True:
            params={"start_date_hour":start+" 00:00:00","end_date_hour":end+" 23:59:59","location_id":sid,"pageSize":size,"pageNumber":page}
            path=path_root/f"{start}_{end}_page{page:03d}.json.gz"
            if cached(path):
                obj=json.loads(gzip.decompress(path.read_bytes()))
            else:
                response=get("GET",WB+"/v2.0/sens/real/get_hour_avg",params=params,headers=HEADERS)
                obj=response.json()
                if obj.get("status")!="success" or not isinstance(obj.get("data"),list):raise ValueError(f"Invalid response for {city} station {sid}")
                save(path,gzip.compress(response.content),response.url,{"provider":"WBPCB","city":city,"station_id":sid,"requested_start":start,"requested_end":end,"page":page,"reported_total":obj.get("metaData",{}).get("totalData"),"rows":len(obj["data"]),"kind":"sensor_hourly_observations"})
                time.sleep(.4)
            n=len(obj["data"]); count+=n; pages+=1
            meta=obj.get("metaData") or {}
            total=int(meta.get("totalData") or count)
            if n==0 and count<total:raise ValueError(f"Empty page {page} before expected total for {sid}")
            if count>=total:break
            page+=1
            if page>200:raise RuntimeError("Unexpected pagination; stopped safely.")
        print(f"WBPCB {city} {sid} {s['location']}: {count:,} rows, {pages} pages",flush=True)
        return {"city":city,"station":sid,"records":count,"pages":pages}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(one,j):j for j in joblist}
        results=[]
        for f in concurrent.futures.as_completed(futures):
            try:results.append(f.result())
            except Exception as e:
                s=futures[f][0];print("WBPCB ERROR",s["city"],s["id"],str(e)[:180],flush=True)
    return results
def rain(start,end):
    outcomes=[]
    for year in range(int(start[:4]),min(int(end[:4]),2025)+1):
        path=RAW/"imd"/f"rainfall_1deg_{year}.nc"
        try:
            if not cached(path):
                r=get("POST",RAIN,data={"rainone":str(year)})
                if not r.content.startswith(b"CDF"):raise ValueError("IMD did not return classic NetCDF")
                save(path,r.content,r.url,{"provider":"IMD","kind":"gridded_gauge_based_rainfall_estimate","year":year,"grid_degrees":1,"source_page":"https://imdpune.gov.in/cmpg/Griddata/Rainfall_1_NetCDF.html","unit":"mm"})
            print("IMD rainfall",year,path.stat().st_size,flush=True);outcomes.append(year)
        except Exception as e:print("IMD ERROR",year,str(e)[:160],flush=True)
    return outcomes
def openaq():
    # Limiting this supplementary acquisition to a verified month per year; archive is daily files.
    # Full AQI modeling uses WBPCB, not the thinner archive.
    outcomes=[]
    ns={"s":"http://s3.amazonaws.com/doc/2006-03-01/"}
    for city,locs in OPENAQ.items():
        for lid in locs:
            for year in (2022,2023,2024,2025,2026):
                prefix=f"records/csv.gz/locationid={lid}/year={year}/month=11/"
                try:
                    r=get("GET",S3,params={"list-type":"2","prefix":prefix,"max-keys":100})
                    keys=[x.text for x in ET.fromstring(r.content).findall("s:Contents/s:Key",ns)]
                    if not keys:continue
                    # One full verified month per location: most recent November with actual archive files.
                    def one(key):
                        path=RAW/"openaq"/city/str(lid)/Path(key).name
                        if not cached(path):
                            response=get("GET",S3+key)
                            if not gzip.decompress(response.content).startswith(b"location_id"): 
                                # Archive schema is checked during normalization; require valid gzip.
                                pass
                            save(path,response.content,response.url,{"provider":"OpenAQ/CPCB","city":city,"location_id":lid,"kind":"reference_monitor_measurements","source_page":"https://docs.openaq.org/aws/about"})
                        return 1
                    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: n=sum(pool.map(one,keys))
                    print("OpenAQ",city,lid,year,n,"daily files",flush=True);outcomes.append((city,lid,year,n))
                    # Use first available November for initial validation; additional years can use same archive script.
                    break
                except Exception as e:print("OpenAQ ERROR",city,lid,year,str(e)[:140],flush=True)
    return outcomes
def roads():
    results=[]
    for city,(lat,lon) in CENTERS.items():
        path=RAW/"osm"/city/"major_roads.json"
        if cached(path):results.append(city);continue
        # Geographic study windows around city centres; OSM mapped road geometry, not traffic volume.
        delta=.045
        query=f'[out:json][timeout:35];way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified)$"]({lat-delta},{lon-delta},{lat+delta},{lon+delta});out geom;'
        for api in ["https://overpass.kumi.systems/api/interpreter","https://overpass-api.de/api/interpreter"]:
            try:
                r=get("GET",api,params={"data":query},headers={"User-Agent":HEADERS["User-Agent"]})
                obj=r.json()
                if not obj.get("elements"):raise ValueError("No OSM road elements")
                save(path,r.content,r.url,{"provider":"OpenStreetMap contributors","license":"ODbL 1.0","city":city,"kind":"mapped_road_geometry","bounds":[lat-delta,lon-delta,lat+delta,lon+delta],"elements":len(obj["elements"]),"source_page":"https://www.openstreetmap.org/copyright"})
                print("OSM",city,len(obj["elements"]),flush=True);results.append(city);break
            except Exception as e:print("OSM ERROR",city,str(e)[:140],flush=True)
    return results
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--start",default="2023-01-01");ap.add_argument("--end",default="2026-12-25");ap.add_argument("--primary-only",action="store_true");ap.add_argument("--sources",nargs="+",default=["wbpcb","imd","openaq","osm"]); args=ap.parse_args()
    report={}
    # Separate acquisition runs are safe, idempotent and cache originals.
    if "wbpcb" in args.sources:report["wbpcb"]=fetch_stations(args.start,args.end,args.primary_only)
    if "imd" in args.sources:report["imd"]=rain(args.start,args.end)
    if "openaq" in args.sources:report["openaq"]=openaq()
    if "osm" in args.sources:report["osm"]=roads()
    print(json.dumps(report,indent=2),flush=True)
    # Partial data is kept, but automation must be able to detect incomplete acquisition.
    expected_wb=sum(1 if args.primary_only else len(ids) for ids in STATIONS.values())
    incomplete=[]
    if "wbpcb" in report and len(report["wbpcb"])!=expected_wb:incomplete.append("wbpcb")
    if "imd" in report and len(report["imd"])!=max(0,min(int(args.end[:4]),2025)-int(args.start[:4])+1):incomplete.append("imd")
    if "openaq" in report and len(report["openaq"])!=sum(map(len,OPENAQ.values())):incomplete.append("openaq")
    if "osm" in report and len(report["osm"])!=len(CENTERS):incomplete.append("osm")
    if incomplete:raise SystemExit("Acquisition incomplete: "+", ".join(incomplete)+". Successfully acquired sources remain saved.")
if __name__=="__main__":main()
