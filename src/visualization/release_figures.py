"""Generate publication figures from actual processed tables. No mock data."""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
from src.data.collect import ROOT
from src.data.prepare import OUT
C={"Siliguri":"#168d80","Malda":"#d97843","Kolkata":"#496bd1"}
INK="#163641";MUTED="#52686f";GRID="#dfe9e7";BG="#f7faf9"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.labelcolor":INK,"text.color":INK,"axes.edgecolor":GRID,"xtick.color":MUTED,"ytick.color":MUTED,"axes.grid":True,"grid.color":GRID,"grid.alpha":0.8,"axes.spines.top":False,"axes.spines.right":False,"figure.facecolor":BG,"axes.facecolor":"white","savefig.facecolor":BG})
ORDER=["Siliguri","Malda","Kolkata"]
def title(fig,header,sub,footer):
    fig.text(.06,.955,header,fontsize=21,fontweight="bold",color=INK,va="top")
    fig.text(.06,.895,sub,fontsize=10.5,color=MUTED,va="top")
    fig.text(.06,.027,footer,fontsize=8,color=MUTED,va="bottom")
def save(fig,path):
    fig.savefig(path,dpi=180,bbox_inches="tight",pad_inches=.16);plt.close(fig)
def coverage(q,dest):
    q=q.sort_values(["city","aqi_coverage"])
    labels=[f"{r.city} · {str(r.station).title()}" for _,r in q.iterrows()]
    fig,ax=plt.subplots(figsize=(12,6.2));fig.subplots_adjust(left=.40,right=.94,top=.79,bottom=.13)
    y=np.arange(len(q));values=q.aqi_coverage.to_numpy()*100
    ax.barh(y,values,color=[C[x] for x in q.city],height=.57)
    ax.set_yticks(y,labels,fontsize=9);ax.invert_yaxis();ax.set_xlim(0,105);ax.set_xlabel("Valid AQI hours / expected hours within station's own observation span (%)")
    ax.grid(axis="y",visible=False)
    for i,v in enumerate(values):ax.text(v+1,i,f"{v:.1f}%",va="center",fontsize=10,fontweight="bold")
    title(fig,"Data coverage: nine monitoring stations","Coverage is measured over each station’s own available time span, not a synthetic complete timeline.","Source: WBPCB historical sensors • Jan 2023–Dec 2026; Old Malda begins March 2024 • derived from station_quality.csv")
    save(fig,dest/"station_coverage.png")
def seasonal(d,dest):
    d=d.copy();d["season"]=d.date.dt.month.map(lambda m:"Winter" if m in [12,1,2] else "Pre-monsoon" if m in [3,4,5] else "Monsoon" if m in [6,7,8,9] else "Post-monsoon")
    means=d.groupby(["season","city"]).aqi.mean().unstack()
    seasons=["Winter","Pre-monsoon","Monsoon","Post-monsoon"];fig,ax=plt.subplots(figsize=(12,5.6));fig.subplots_adjust(left=.10,right=.96,top=.76,bottom=.17);x=np.arange(4);w=.23
    for i,city in enumerate(ORDER):
        vals=means.loc[seasons,city].to_numpy();bars=ax.bar(x+(i-1)*w,vals,w,color=C[city],label=city)
        for bar,v in zip(bars,vals):ax.text(bar.get_x()+bar.get_width()/2,v+2,f"{v:.0f}",ha="center",fontsize=9)
    ax.set_xticks(x,seasons);ax.set_ylabel("Mean daily study AQI");ax.set_ylim(0,max(means.max())*1.22);ax.legend(loc="upper center",bbox_to_anchor=(.5,1.12),ncol=3,frameon=False);ax.grid(axis="x",visible=False)
    title(fig,"Pollution has a strong seasonal pattern","Winter means exceed monsoon means in every city in this study dataset.","Source: WBPCB • 2023–2026 • daily mean of hourly station medians, ≥18 observed hours; not official city AQI.")
    save(fig,dest/"seasonal_aqi.png")
def compare(metrics,dest):
    names=["Persistence","Linear Regression","Random Forest","XGBoost","ARIMA","Prophet"]
    fig,axes=plt.subplots(2,3,figsize=(14,9),sharey=False);fig.subplots_adjust(left=.16,right=.98,top=.82,bottom=.10,wspace=.40,hspace=.65)
    hold=metrics[metrics.split=="holdout"]
    for row,(gran,heading) in enumerate([("hourly","24-hour"),("daily","7-day")]):
        selected=hold[hold.granularity==gran]
        subset_names=[n for n in names if n in set(selected.model)]
        maxval=selected.mae.max()*1.17
        for col,city in enumerate(ORDER):
            ax=axes[row,col];m=selected[selected.city==city].set_index("model").reindex(subset_names)
            vals=m.mae.to_numpy();chosen=m.selected_on_validation.fillna(False).astype(bool).to_numpy()
            bars=ax.barh(range(len(vals)),vals,color=[C[city] if v else "#bacbc9" for v in chosen],height=.61)
            ax.set_yticks(range(len(vals)),[n.replace("Linear Regression","Linear Reg.").replace("Random Forest","Random Forest") for n in subset_names],fontsize=8);ax.invert_yaxis();ax.set_xlim(0,maxval);ax.set_title(f"{city} | {heading}",fontweight="bold",loc="left",fontsize=12);ax.set_xlabel("Holdout MAE (AQI points)",fontsize=9);ax.grid(axis="y",visible=False)
            for y,(v,ch) in enumerate(zip(vals,chosen)):
                if np.isfinite(v):ax.text(v+.25,y,f"{v:.2f}"+(" *" if ch else ""),va="center",fontsize=8,fontweight="bold" if ch else "normal")
    title(fig,"Model comparison on the independent holdout","Lower MAE is better. Colored bars (*) identify the model selected using validation MAE—not hindsight.","Source: actual model_metrics.csv • 12 rolling origins per split × 24 hourly or 7 daily steps • persistence is the baseline.")
    save(fig,dest/"holdout_mae.png")
def forecast_example(back,metrics,dest):
    chosen=metrics[(metrics.city=="Siliguri")&(metrics.granularity=="hourly")&(metrics.split=="holdout")&metrics.selected_on_validation].iloc[0].model
    b=back[(back.city=="Siliguri")&(back.granularity=="hourly")&(back.split=="holdout")&(back.model==chosen)]
    # Explicitly choose the first recorded holdout origin, not the lowest-error or best-looking case.
    origin=b.origin.min();b=b[b.origin==origin].sort_values("step")
    fig,ax=plt.subplots(figsize=(11,4.6));fig.subplots_adjust(left=.1,right=.97,top=.73,bottom=.18)
    ax.plot(b.step,b.actual,"o-",color=C["Siliguri"],lw=2.1,ms=4,label="Observed study AQI")
    ax.plot(b.step,b.predicted,"o--",color=C["Malda"],lw=2.1,ms=4,label=f"{chosen} prediction")
    ax.set_xlabel("Hours after forecast origin");ax.set_ylabel("AQI study statistic");ax.legend(frameon=False,loc="best");ax.set_xticks([1,4,8,12,16,20,24]);ax.grid(axis="x",visible=False)
    title(fig,"A single, untouched holdout forecast","Siliguri, first 24-hour holdout origin; all horizon predictions are recursive.","Source: backtest_predictions.parquet • origin "+str(origin)+" IST • example only; aggregate scores reported separately.")
    save(fig,dest/"forecast_example.png")
def architecture(dest):
    fig,ax=plt.subplots(figsize=(13,5.0));ax.set_xlim(0,13);ax.set_ylim(0,5);ax.axis("off")
    def rect(x,y,w,h,header,body,color="#ffffff"):
        patch=FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.07,rounding_size=0.12",edgecolor="#a8c5bf",facecolor=color,linewidth=1.4);ax.add_patch(patch)
        ax.text(x+.15,y+h-.28,header,fontweight="bold",fontsize=12,va="top",color=INK)
        ax.text(x+.15,y+h-.68,body,fontsize=9.5,va="top",color=MUTED,linespacing=1.35)
    def arrow(a,b):
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=13,lw=1.6,color="#638d85"))
    rect(.15,1.55,2.35,2.3,"01 · Acquire","Public WBPCB / IMD\nOpenAQ / OSM\nRaw city/station cache\nURL + time + SHA-256")
    rect(2.95,1.55,2.35,2.3,"02 · Validate","Typed, bounded fields\nDeduplicate station-hour\nRetain missingness\nCity median / daily mean")
    rect(5.75,2.85,2.7,1.55,"03A · Explore","Seasonality / clusters\nIsolation Forest / roads")
    rect(5.75,.95,2.7,1.55,"03B · Forecast","Lag + calendar features\n70 / 15 / 15 chronological")
    rect(8.9,1.55,1.85,2.3,"04 · Snapshot","Parquet / CSV\nGeoJSON + audit\nForecast metadata")
    rect(11.15,1.55,1.68,2.3,"05 · Serve","Streamlit\nPlotly\n8 views\nRead-only")
    arrow((2.5,2.7),(2.95,2.7));arrow((5.3,2.75),(5.75,3.45));arrow((5.3,2.5),(5.75,1.7));arrow((8.45,3.45),(8.9,2.9));arrow((8.45,1.7),(8.9,2.4));arrow((10.75,2.7),(11.15,2.7))
    ax.text(.15,.35,"Offline research pipeline",fontweight="bold",color="#168d80",fontsize=11);ax.text(11.15,.35,"Runtime",fontweight="bold",color="#168d80",fontsize=11)
    fig.subplots_adjust(left=.025,right=.98,top=.95,bottom=.04)
    fig.savefig(dest/"architecture.svg",bbox_inches="tight",pad_inches=.15);plt.close(fig)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=ROOT/"docs/assets");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    q=pd.read_csv(OUT/"station_quality.csv");d=pd.read_parquet(OUT/"city_daily.parquet");m=pd.read_csv(OUT/"model_metrics.csv");b=pd.read_parquet(OUT/"backtest_predictions.parquet")
    coverage(q,a.out);seasonal(d,a.out);compare(m,a.out);forecast_example(b,m,a.out);architecture(a.out)
    print("Generated five research figures from verified-run tables at",a.out)
if __name__=="__main__":main()
