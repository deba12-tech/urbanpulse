"""Independent integrity and holdout audit; runs against acquired real data."""
from __future__ import annotations
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from src.data.collect import ROOT
from src.data.prepare import OUT
def check(condition,message):
    if not condition:raise RuntimeError(message)
def verify_sources(manifest,root=ROOT):
    base=root.resolve()
    for item in manifest:
        f=(base/item["path"]).resolve()
        check(f.is_relative_to(base),"Source manifest path outside root")
        check(f.is_file(),f"Missing source file: {item['path']}")
        check(f.stat().st_size==item["bytes"],f"Source byte count mismatch: {item['path']}")
        check(hashlib.sha256(f.read_bytes()).hexdigest()==item["sha256"],f"Source checksum mismatch: {item['path']}")
    return len(manifest)
def verify_results(root=ROOT,out=OUT):
    manifest=json.loads((out/"source_manifest.json").read_text(encoding="utf-8"))
    n_files=verify_sources(manifest,root)
    station=pd.read_parquet(out/"station_hourly.parquet")
    hourly=pd.read_parquet(out/"city_hourly.parquet")
    daily=pd.read_parquet(out/"city_daily.parquet")
    ref=pd.read_parquet(out/"reference.parquet")
    quality=pd.read_csv(out/"station_quality.csv")
    summary=json.loads((out/"summary.json").read_text(encoding="utf-8"))
    check(len(station)==summary["station_observations"]==int(quality.clean_rows.sum()),"Station count mismatch")
    check(not station.duplicated(["station_id","timestamp"]).any(),"Duplicate station-hour key")
    check(station.aqi.dropna().between(0,500).all(),"Out-of-range AQI")
    check(daily.loc[daily.aqi.notna(),"aqi_hours"].ge(18).all(),"Daily coverage rule violated")
    check(len(ref)==summary["reference_measurements"],"Reference dataset count mismatch")
    metrics=pd.read_csv(out/"model_metrics.csv")
    back=pd.read_parquet(out/"backtest_predictions.parquet")
    future=pd.read_parquet(out/"forecasts.parquet")
    meta=json.loads((out/"forecast_metadata.json").read_text(encoding="utf-8"))
    for gran,obs,timecol in [("hourly",hourly,"timestamp"),("daily",daily,"date")]:
        matched=back[back.granularity==gran].merge(obs[["city",timecol,"aqi"]].rename(columns={timecol:"timestamp"}),on=["city","timestamp"],how="left",validate="many_to_one")
        check(np.allclose(matched.actual,matched.aqi,rtol=0,atol=1e-10),"Backtest actual differs from observation")
    keys=["city","granularity","split","model"];rows=[]
    for key,g in back.groupby(keys):
        rows.append({**dict(zip(keys,key)),"mae_calc":mean_absolute_error(g.actual,g.predicted),"rmse_calc":np.sqrt(mean_squared_error(g.actual,g.predicted)),"r2_calc":r2_score(g.actual,g.predicted),"n_calc":len(g)})
    calc=pd.DataFrame(rows)
    joined=metrics.merge(calc,on=keys,how="outer",validate="one_to_one",indicator=True)
    check(joined._merge.eq("both").all(),"Model result group mismatch")
    check((joined.n_comparisons==joined.n_calc).all(),"Comparison count mismatch")
    diff={k:float((joined[k]-joined[k+"_calc"]).abs().max()) for k in ["mae","rmse","r2"]}
    check(all(v<1e-9 for v in diff.values()),"Metric recalculation differs")
    runs=set()
    for item in meta:
        city,gran=item["city"],item["granularity"];runs.add((city,gran))
        z=back[(back.city==city)&(back.granularity==gran)]
        for split,low,high in [("validation",item["train_end"],item["validation_end"]),("holdout",item["validation_end"],item["holdout_end"])]:
            a=z[z.split==split]
            check(len(a)>0 and (a.timestamp>pd.Timestamp(low)).all() and (a.timestamp<=pd.Timestamp(high)).all() and (a.timestamp>a.origin).all(),"Nonchronological evaluation pair")
            offsets=(a.timestamp-a.origin).dt.total_seconds()/(3600 if gran=="hourly" else 86400)
            check(np.allclose(offsets,a.step),"Forecast step timestamp mismatch")
        chosen=metrics[(metrics.city==city)&(metrics.granularity==gran)&(metrics.split=="validation")].sort_values("mae").iloc[0].model
        check(chosen==item["selected_model"],"Selected model does not minimize validation MAE")
        g=future[(future.city==city)&(future.granularity==gran)]
        check(len(g)==item["forecast_horizon"] and g.kind.eq("model_prediction").all() and (g.timestamp>g.origin).all(),"Missing or mislabeled forecast steps")
        check(g.model.eq(chosen).all(),"Forecast model differs from validated selection")
    expected={(c,g) for c in station.city.unique() for g in ("hourly","daily")}
    check(runs==expected,"Incomplete city/horizon runs")
    return {"source_files_sha256_verified":n_files,"raw_wbpcb_rows":int(quality.raw_rows.sum()),"clean_station_hourly":len(station),"duplicate_rows_removed":int(quality.duplicates.sum()),"reference_measurement_rows":len(ref),"city_hourly_rows":len(hourly),"city_daily_rows":len(daily),"observed_backtest_pairs_verified":len(back),"metric_rows_recomputed":len(metrics),"max_absolute_metric_difference":diff,"chronological_city_horizon_runs":len(meta),"forecast_steps":len(future),"status":"passed"}
def compare_reference(root=ROOT,out=OUT):
    """Compare this run to the committed benchmark only when source hashes match."""
    reference=root/"reports"/"verified-run"
    def digests(path):
        return {x["path"]:x["sha256"] for x in json.loads(path.read_text(encoding="utf-8"))}
    check(digests(out/"source_manifest.json")==digests(reference/"source_manifest.json"),"Source snapshot differs from original benchmark; do not compare as exact reproduction")
    count_keys=["station_observations","reference_measurements","hourly_city_aggregates","daily_city_aggregates","valid_aqi"]
    a=json.loads((out/"summary.json").read_text(encoding="utf-8"));b=json.loads((reference/"summary.json").read_text(encoding="utf-8"))
    check(all(a[k]==b[k] for k in count_keys),"Benchmark count differs")
    keys=["city","granularity","split","model"]
    a=pd.read_csv(out/"model_metrics.csv").sort_values(keys).reset_index(drop=True)
    b=pd.read_csv(reference/"model_metrics.csv").sort_values(keys).reset_index(drop=True)
    check(a[keys].equals(b[keys]) and a.selected_on_validation.equals(b.selected_on_validation) and a.n_comparisons.equals(b.n_comparisons),"Benchmark model coverage or validation selection differs")
    diffs={k:float((a[k]-b[k]).abs().max()) for k in ("mae","rmse","r2")}
    for k in diffs:
        check(np.allclose(a[k],b[k],rtol=1e-4,atol=1e-4),f"Benchmark metric differs: {k}")
    return {"reference_snapshot_hashes_match":True,"reference_metric_rows":len(a),"max_absolute_reference_metric_difference":diffs,"selection_matches":True}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--write-report",type=Path);ap.add_argument("--compare-reference",action="store_true");args=ap.parse_args()
    result=verify_results()
    if args.compare_reference:result["benchmark_comparison"]=compare_reference()
    if args.write_report:
        args.write_report.parent.mkdir(parents=True,exist_ok=True);args.write_report.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
