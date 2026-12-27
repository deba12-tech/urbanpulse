"""Chronological AQI forecasts with independent holdout and rolling origins."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS","2")
import warnings,json,math,argparse
import numpy as np,pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from xgboost import XGBRegressor
from statsmodels.tsa.arima.model import ARIMA
from prophet import Prophet
from src.data.prepare import OUT
warnings.filterwarnings("ignore",category=RuntimeWarning)
CONFIG={"hourly":{"freq":"h","horizon":24,"lags":[1,2,3,6,12,24,48,168],"windows":[3,12,24,168]},"daily":{"freq":"D","horizon":7,"lags":[1,2,3,7,14,28],"windows":[3,7,14,28]}}
def time_features(index):
    ix=pd.DatetimeIndex(index)
    return np.array([np.sin(2*np.pi*ix.hour/24),np.cos(2*np.pi*ix.hour/24),np.sin(2*np.pi*ix.dayofweek/7),np.cos(2*np.pi*ix.dayofweek/7),np.sin(2*np.pi*ix.dayofyear/365.25),np.cos(2*np.pi*ix.dayofyear/365.25)]).T
def training_frame(y,conf):
    # For target y[t], features depend exclusively on preceding observations and calendar.
    feat={f"lag_{l}":y.shift(l) for l in conf["lags"]}
    feat.update({f"mean_{w}":y.shift(1).rolling(w,min_periods=max(1,w//3)).mean() for w in conf["windows"]})
    x=pd.DataFrame(feat,index=y.index)
    return np.column_stack([x.to_numpy(),time_features(y.index)])
def at_features(history,times,conf):
    lags=[history[:,-l] for l in conf["lags"]]
    means=[]
    for w in conf["windows"]:
        tail=history[:,-w:];cnt=np.isfinite(tail).sum(axis=1)
        sums=np.nansum(tail,axis=1)
        means.append(np.divide(sums,cnt,out=np.full(len(cnt),np.nan),where=cnt>=max(1,w//3)))
    return np.column_stack([*lags,*means,time_features(times)])
def fit_tree(name,x,y):
    if name=="Linear Regression":
        model=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),LinearRegression())
    elif name=="Random Forest":
        model=make_pipeline(SimpleImputer(strategy="median"),RandomForestRegressor(n_estimators=65,max_depth=13,min_samples_leaf=4,n_jobs=2,random_state=42))
    else:
        model=make_pipeline(SimpleImputer(strategy="median"),XGBRegressor(n_estimators=100,max_depth=5,learning_rate=.055,subsample=.85,colsample_bytree=.9,n_jobs=2,random_state=42,objective="reg:squarederror"))
    good=np.isfinite(y)
    model.fit(x[good],y[good]);return model
def fit_models(y,conf,granularity,end):
    hist=y.iloc[:end];x=training_frame(hist,conf);yv=hist.to_numpy()
    names=["Linear Regression","Random Forest","XGBoost"]
    models={"Persistence":None}
    for n in names:
        models[n]=fit_tree(n,x,yv)
    if granularity=="daily":
        for n in ["ARIMA","Prophet"]:
            try:
                if n=="ARIMA":models[n]=ARIMA(hist,order=(2,0,1),enforce_stationarity=False,enforce_invertibility=False).fit()
                else:
                    frame=pd.DataFrame({"ds":hist.index,"y":hist.to_numpy()}).dropna()
                    m=Prophet(daily_seasonality=False,weekly_seasonality=True,yearly_seasonality=True,uncertainty_samples=0)
                    m.fit(frame);models[n]=m
            except Exception as e:print("OPTIONAL MODEL FAILED",n,type(e).__name__,str(e)[:150],flush=True)
    return models
def predict_batch(name,model,y,origins,conf):
    h=conf["horizon"];freq=conf["freq"];offset=pd.tseries.frequencies.to_offset(freq)
    if name=="Persistence":
        latest=[]
        for o in origins:
            hst=y.iloc[:o+1].dropna();latest.append(float(hst.iloc[-1]) if len(hst) else np.nan)
        return np.repeat(np.array(latest)[:,None],h,axis=1)
    if name=="Prophet":
        preds=[]
        for o in origins:
            ts=pd.date_range(y.index[o]+offset,periods=h,freq=freq)
            preds.append(model.predict(pd.DataFrame({"ds":ts})).yhat.to_numpy())
        return np.clip(np.array(preds),0,500)
    if name=="ARIMA":
        preds=[]
        for o in origins:
            # Fixed coefficients learned only in training; filter observations through the origin.
            try:
                hist=y.iloc[:o+1]
                fitted=ARIMA(hist,order=(2,0,1),enforce_stationarity=False,enforce_invertibility=False).filter(model.params)
                preds.append(np.asarray(fitted.forecast(h)))
            except Exception:preds.append(np.repeat(np.nan,h))
        return np.clip(np.array(preds),0,500)
    k=max(conf["lags"]+conf["windows"])
    hist=np.full((len(origins),k),np.nan)
    for i,o in enumerate(origins):
        a=y.iloc[max(0,o-k+1):o+1].to_numpy();hist[i,-len(a):]=a
    result=[]
    for s in range(1,h+1):
        ts=pd.DatetimeIndex([y.index[o]+s*offset for o in origins])
        pred=np.clip(model.predict(at_features(hist,ts,conf)),0,500)
        result.append(pred);hist=np.column_stack([hist[:,1:],pred])
    return np.array(result).T
def origin_positions(y,start,end,h,limit=12):
    # All forecasts completed inside the respective time slice. No overlap leakage at training boundary.
    first=max(0,start-1);last=end-h-1
    if last<first:return []
    cand=np.linspace(first,last,num=min(limit,last-first+1),dtype=int)
    return list(dict.fromkeys(int(o) for o in cand if y.iloc[max(0,o-7):o+1].notna().any()))
def evaluate(models,y,origins,conf,city,gran,split):
    rows=[];scores=[]
    h=conf["horizon"];off=pd.tseries.frequencies.to_offset(conf["freq"])
    if not origins:return rows,scores
    for name,model in models.items():
        try:pred=predict_batch(name,model,y,origins,conf)
        except Exception as exc:
            print("FORECAST ERROR",city,gran,split,name,type(exc).__name__,str(exc)[:100],flush=True);continue
        actual=np.array([y.iloc[o+1:o+h+1].to_numpy() for o in origins])
        valid=np.isfinite(actual)&np.isfinite(pred)
        if valid.sum()<2:continue
        a,p=actual[valid],pred[valid]
        scores.append({"city":city,"granularity":gran,"split":split,"model":name,"horizon":h,"evaluation_origins":len(origins),"n_comparisons":int(valid.sum()),"mae":float(mean_absolute_error(a,p)),"rmse":float(np.sqrt(mean_squared_error(a,p))),"r2":float(r2_score(a,p)),"bias":float(np.mean(p-a))})
        for i,o in enumerate(origins):
            for step in range(1,h+1):
                if valid[i,step-1]:
                    rows.append({"city":city,"granularity":gran,"split":split,"model":name,"origin":y.index[o],"timestamp":y.index[o]+step*off,"step":step,"actual":actual[i,step-1],"predicted":pred[i,step-1]})
    return rows,scores
def train_city(y,city,gran):
    conf=CONFIG[gran];h=conf["horizon"];n=len(y)
    if y.notna().sum()<max(90,4*h) or n<max(conf["lags"])*2:return [],[],[],{}
    first=int(n*.70);second=int(n*.85)
    val_orig=origin_positions(y,first,second,h)
    test_orig=origin_positions(y,second,n,h)
    print("TRAIN",city,gran,"length",n,"nonmissing",y.notna().sum(),"split",y.index[first],y.index[second],flush=True)
    val_models=fit_models(y,conf,gran,first)
    val_rows,val_scores=evaluate(val_models,y,val_orig,conf,city,gran,"validation")
    if not val_scores:return [],[],[],{}
    best=min(val_scores,key=lambda s:s["mae"])["model"]
    test_models=fit_models(y,conf,gran,second)
    test_rows,test_scores=evaluate(test_models,y,test_orig,conf,city,gran,"holdout")
    for s in val_scores+test_scores:s["selected_on_validation"]=s["model"]==best
    # Refit the selected model only after holdout metrics are frozen.
    if best=="Persistence":final_model=None
    elif best in ("Linear Regression","Random Forest","XGBoost"):
        final_model=fit_tree(best,training_frame(y,conf),y.to_numpy())
    else:
        final_model=fit_models(y,conf,gran,n)[best]
    origin=int(np.flatnonzero(y.notna().to_numpy())[-1])
    future=predict_batch(best,final_model,y,[origin],conf)[0]
    residual=np.array([r["actual"]-r["predicted"] for r in val_rows if r["model"]==best])
    low,high=(np.quantile(residual,[.10,.90]) if len(residual)>=20 else (np.nan,np.nan))
    off=pd.tseries.frequencies.to_offset(conf["freq"])
    result=[{"city":city,"granularity":gran,"model":best,"origin":y.index[origin],"timestamp":y.index[origin]+step*off,"step":step,"predicted_aqi":float(future[step-1]),"empirical_low":float(np.clip(future[step-1]+low,0,500)),"empirical_high":float(np.clip(future[step-1]+high,0,500)),"kind":"model_prediction"} for step in range(1,h+1)]
    meta={"city":city,"granularity":gran,"selected_model":best,"observed_count":int(y.notna().sum()),"time_grid":n,"missing":int(y.isna().sum()),"train_end":str(y.index[first-1]),"validation_end":str(y.index[second-1]),"holdout_end":str(y.index[-1]),"validation_origins":len(val_orig),"holdout_origins":len(test_orig),"forecast_origin":str(y.index[origin]),"forecast_horizon":h}
    print("BEST",city,gran,best,flush=True)
    return val_rows+test_rows,val_scores+test_scores,result,meta
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--strict",action="store_true",help="Fail if one of the six expected city/horizon runs is missing");args=ap.parse_args()
    obs=[];scores=[];future=[];meta=[]
    for gran,filename,col in [("hourly","city_hourly.parquet","timestamp"),("daily","city_daily.parquet","date")]:
        frame=pd.read_parquet(OUT/filename)
        for city,d in frame.groupby("city"):
            y=d.set_index(col).aqi.sort_index().asfreq(CONFIG[gran]["freq"])
            try:
                a,b,c,m=train_city(y,city,gran);obs+=a;scores+=b;future+=c
                if m:meta.append(m)
            except Exception as e:
                print("TRAINING ERROR",city,gran,type(e).__name__,str(e)[:250],flush=True)
            # Checkpoint each completed city so interruptions retain finished outputs.
            if scores:pd.DataFrame(scores).to_csv(OUT/"model_metrics.csv",index=False)
            if obs:pd.DataFrame(obs).to_parquet(OUT/"backtest_predictions.parquet",index=False)
            if future:pd.DataFrame(future).to_parquet(OUT/"forecasts.parquet",index=False)
            (OUT/"forecast_metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    print("TRAINING COMPLETE",len(meta),"city/granularity runs",flush=True)
    if args.strict and len(meta)!=6:raise SystemExit("Incomplete forecast runs: expected all six city/horizon pairs")
if __name__=="__main__":main()
