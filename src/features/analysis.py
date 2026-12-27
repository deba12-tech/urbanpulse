"""Retrospective environmental pattern analysis; clusters are descriptive, not causal."""
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import kruskal,spearmanr
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.cluster import KMeans,DBSCAN
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score
from src.data.prepare import OUT
FEATURES=["aqi","pm25","pm10","temperature","humidity"]
def season(m):return "Winter" if m in (12,1,2) else "Pre-monsoon" if m in (3,4,5) else "Monsoon" if m in (6,7,8,9) else "Post-monsoon"
def main():
    d=pd.read_parquet(OUT/"city_daily.parquet").sort_values("date")
    d["season"]=d.date.dt.month.map(season)
    rows=[];summary={}
    for city,g in d.groupby("city"):
        # Retain only days with observed AQI and sufficient input fields.
        sub=g.loc[g.aqi.notna() & (g[FEATURES].notna().sum(axis=1)>=4)].copy()
        if len(sub)<60:continue
        split=max(30,int(.75*len(sub)));train=sub.iloc[:split]
        imp=SimpleImputer(strategy="median");scale=StandardScaler()
        xtr=scale.fit_transform(imp.fit_transform(train[FEATURES]))
        x=scale.transform(imp.transform(sub[FEATURES]))
        km=KMeans(n_clusters=4,n_init=10,random_state=42).fit(xtr)
        sub["kmeans_cluster"]=km.predict(x)
        # DBSCAN is descriptive on full standardized sample, not an out-of-sample classifier.
        db=DBSCAN(eps=.85,min_samples=8);sub["dbscan_cluster"]=db.fit_predict(x)
        iso=IsolationForest(n_estimators=100,contamination=.03,random_state=42,n_jobs=2).fit(xtr)
        sub["anomaly"]=iso.predict(x)==-1;sub["anomaly_score"]=-iso.score_samples(x)
        rows.append(sub[["city","date","kmeans_cluster","dbscan_cluster","anomaly","anomaly_score"]])
        groups=[x.aqi.dropna().values for _,x in g.groupby("season") if x.aqi.notna().sum()>8]
        p=float(kruskal(*groups).pvalue) if len(groups)>1 else None
        corr={}
        for pcol in ["pm25","pm10","temperature","humidity","rainfall_mm"]:
            if pcol not in g:continue
            xy=g[["aqi",pcol]].dropna()
            if len(xy)>10:corr[pcol]=float(spearmanr(xy.aqi,xy[pcol]).statistic)
        summary[city]={"days":len(sub),"training_days":split,"kmeans_silhouette":float(silhouette_score(xtr,km.labels_)),"dbscan_clusters":int(len(set(sub.dbscan_cluster)-{-1})),"dbscan_noise_days":int((sub.dbscan_cluster==-1).sum()),"anomaly_days":int(sub.anomaly.sum()),"season_kruskal_p":p,"spearman":corr}
    if rows:pd.concat(rows,ignore_index=True).to_parquet(OUT/"patterns.parquet",index=False)
    (OUT/"statistical_analysis.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    d.groupby(["city","season"])[["aqi","pm25","pm10","temperature","humidity"]].agg(["mean","median","count"]).to_csv(OUT/"seasonal_summary.csv")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
