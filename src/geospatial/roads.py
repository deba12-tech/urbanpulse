"""Convert public OSM mapped ways to projected lengths, not traffic estimates."""
import json
import geopandas as gpd
from shapely.geometry import LineString,box
import pandas as pd
from src.data.collect import RAW
from src.data.prepare import OUT
def main():
    records=[]
    geo=OUT/"roads";geo.mkdir(parents=True,exist_ok=True)
    for path in RAW.glob("osm/*/major_roads.json"):
        city=path.parent.name;obj=json.loads(path.read_text(encoding="utf-8"));meta=json.loads(path.with_suffix(".json.meta.json").read_text())
        rows=[]
        for e in obj.get("elements",[]):
            points=[(n["lon"],n["lat"]) for n in e.get("geometry",[]) if "lat" in n and "lon" in n]
            if len(points)<2:continue
            rows.append({"osm_id":str(e["id"]),"highway":e.get("tags",{}).get("highway","unknown"),"name":e.get("tags",{}).get("name",""),"geometry":LineString(points)})
        if not rows:continue
        g=gpd.GeoDataFrame(rows,crs="EPSG:4326").drop_duplicates("osm_id")
        south,west,north,east=meta["bounds"]
        bounds=gpd.GeoDataFrame(geometry=[box(west,south,east,north)],crs="EPSG:4326")
        g=gpd.clip(g,bounds).to_crs(32645);g["length_km"]=g.length/1000
        area=bounds.to_crs(32645).area.iloc[0]/1e6
        records.append({"city":city,"mapped_road_km":float(g.length.sum()/1000),"study_area_km2":float(area),"density_km_per_km2":float(g.length.sum()/1000/area),"way_count":len(g),"source":"OpenStreetMap contributors (ODbL)"})
        g.to_crs(4326).to_file(geo/f"{city}.geojson",driver="GeoJSON")
    if records:pd.DataFrame(records).to_csv(OUT/"road_metrics.csv",index=False)
    print(records)
if __name__=="__main__":main()
