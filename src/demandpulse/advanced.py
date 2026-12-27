"""DemandPulse 2.0: pre-validation tuning, candidate selection, separate calibration,
and a retrospective same-window comparison with the frozen V1 archive.
All new methods were motivated after V1's holdout results were known; no claim of a
fresh independent test or unbiased future performance is made.
"""
from __future__ import annotations
import json,logging,math
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor
from .config import DATA, ARTIFACTS
from .forecast import score, summarize_predictions
from .ingest import digest

V2=ARTIFACTS/"v2"
H=7
# Small, declared grids: all parameter choices use only four origins before V1 validation.
GRIDS={
 "weekday_mean":[{"weeks":4},{"weeks":8},{"weeks":12}],
 "weekday_shrinkage":[{"weeks":8,"weight":.6},{"weeks":8,"weight":.85}],
 "croston_sba":[{"alpha":.05},{"alpha":.15},{"alpha":.3}],
 "tsb":[{"alpha":.1,"beta":.05},{"alpha":.1,"beta":.15},{"alpha":.25,"beta":.15}],
 "direct_ridge":[{"alpha":10.},{"alpha":100.}],
 "direct_hgb":[{"leaves":15,"l2":5.},{"leaves":31,"l2":10.}],
 "direct_hurdle":[{"alpha":10.,"c":.5},{"alpha":100.,"c":2.}],
}
NAMES={"v1_selected":"V1 trailing 28-day mean","weekday_mean":"Weekday seasonal mean",
       "weekday_shrinkage":"Weekday shrinkage","croston_sba":"Croston-SBA intermittent",
       "tsb":"TSB intermittent","direct_ridge":"Direct horizon ridge",
       "direct_hgb":"Direct horizon gradient boosting","direct_hurdle":"Direct two-part hurdle"}
NUM=["horizon","weekday_sin","weekday_cos","month_sin","month_cos","lag_1","lag_7","lag_14","lag_28",
     "mean_7","mean_14","mean_28","mean_56","std_28","positive_rate_7","positive_rate_28","positive_rate_56",
     "positive_mean_28","median_28","max_28","days_since_positive","weekday_mean_4","weekday_mean_8","trend"]

def croston_sba(values,alpha):
    """Syntetos-Boylan correction of classic Croston rate. All inputs observed."""
    a=np.asarray(values,dtype=float)
    events=np.flatnonzero(a>0)
    if not len(events):return 0.
    size=float(a[events[0]])
    interval=float(events[0]+1)
    prev=int(events[0])
    for t in events[1:]:
        size=alpha*a[t]+(1-alpha)*size
        interval=alpha*(t-prev)+(1-alpha)*interval
        prev=int(t)
    return float(max(0.,(1-alpha/2)*size/max(interval,1e-9)))

def tsb(values,alpha,beta):
    """Teunter-Syntetos-Babai probability and size updating."""
    a=np.asarray(values,dtype=float)
    if not len(a) or not (a>0).any():return 0.
    p=0.
    q=0.
    seen=False
    for v in a:
        p=beta*float(v>0)+(1-beta)*p
        if v>0:
            q=float(v) if not seen else alpha*v+(1-alpha)*q
            seen=True
    return float(max(0,p*q))

def seasonal_values(s,day,weeks):
    select=s.loc[s.index.dayofweek==day.dayofweek].tail(weeks)
    return float(select.mean()) if len(select) else float(s.tail(28).mean())

def direct_frames(panel,train=True):
    """One row per SKU/origin/horizon, target date at most supplied last observation.
    Features include origin day actual and prior values only and known future calendar.
    Train target for horizon h is observed y(origin+h); prediction target is not read.
    """
    rows=[]
    for sku in panel.columns:
        s=panel[sku].astype(float)
        pos=(s>0).astype(float)
        n=np.arange(len(s))
        last_positive=np.maximum.accumulate(np.where(s.values>0,n,-1))
        b=pd.DataFrame(index=s.index)
        b["sku"]=str(sku)
        for lag in (1,7,14,28):b[f"lag_{lag}"]=s.shift(lag-1)
        for k in (7,14,28,56):b[f"mean_{k}"]=s.rolling(k,min_periods=1).mean()
        b["std_28"]=s.rolling(28,min_periods=1).std(ddof=0)
        for k in (7,28,56):b[f"positive_rate_{k}"]=pos.rolling(k,min_periods=1).mean()
        b["positive_mean_28"]=s.rolling(28,min_periods=1).sum()/pos.rolling(28,min_periods=1).sum().replace(0,np.nan)
        b["positive_mean_28"]=b["positive_mean_28"].fillna(0)
        b["median_28"]=s.rolling(28,min_periods=1).median()
        b["max_28"]=s.rolling(28,min_periods=1).max()
        b["days_since_positive"]=np.minimum(n-last_positive,56)
        b["trend"]=b["mean_7"]-s.shift(7).rolling(7,min_periods=1).mean()
        for h in range(1,H+1):
            f=b.copy()
            target_dates=f.index+pd.Timedelta(days=h)
            f["horizon"]=h
            w=2*np.pi*target_dates.dayofweek/7
            m=2*np.pi*(target_dates.month-1)/12
            f["weekday_sin"]=np.sin(w);f["weekday_cos"]=np.cos(w)
            f["month_sin"]=np.sin(m);f["month_cos"]=np.cos(m)
            for weeks in (4,8):
                matched=pd.concat([s.shift(7-h+7*i) for i in range(weeks)],axis=1)
                f[f"weekday_mean_{weeks}"]=matched.mean(axis=1)
            f["origin"]=f.index
            f["day"]=target_dates
            if train:
                f["actual"]=s.shift(-h)
                # all rows have 56 previous calendar values including the actual origin.
                f=f.iloc[55:].dropna(subset=["actual",*NUM])
            else:
                f=f.iloc[[-1]]
            rows.append(f.reset_index(drop=True))
    return pd.concat(rows,ignore_index=True)

def preprocessing(scale):
    return ColumnTransformer([("sku",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["sku"]),
                              ("continuous",StandardScaler() if scale else "passthrough",NUM)])

def direct_predict(train, future, method, params):
    if (train.day>train.origin.max()+pd.Timedelta(days=H)).any():raise ValueError("Invalid target")
    if train.day.max()>future.origin.iloc[0]:raise ValueError("Leakage: future training target")
    X=train[["sku",*NUM]]
    y=train.actual
    F=future[["sku",*NUM]]
    if method=="direct_ridge":
        model=make_pipeline(preprocessing(True),Ridge(alpha=params["alpha"]))
        model.fit(X,y)
        return np.maximum(model.predict(F),0.)
    if method=="direct_hgb":
        model=make_pipeline(preprocessing(False),HistGradientBoostingRegressor(max_iter=70,max_leaf_nodes=params["leaves"],
            min_samples_leaf=40,l2_regularization=params["l2"],early_stopping=False,random_state=42))
        model.fit(X,y)
        return np.maximum(model.predict(F),0.)
    if method=="direct_hurdle":
        occ=y>0
        if not occ.any():return np.zeros(len(F))
        magnitude=make_pipeline(preprocessing(True),Ridge(alpha=params["alpha"]))
        magnitude.fit(X.loc[occ],y.loc[occ])
        if occ.all():prob=np.ones(len(F))
        else:
            classifier=make_pipeline(preprocessing(True),LogisticRegression(C=params["c"],max_iter=300,random_state=42))
            classifier.fit(X,occ)
            prob=classifier.predict_proba(F)[:,1]
        return np.maximum(magnitude.predict(F),0.)*prob
    raise ValueError(method)

def predict(panel,method,params,cache=None):
    future_days=pd.date_range(panel.index[-1]+pd.Timedelta(days=1),periods=H)
    if method.startswith("direct_"):
        if cache is None:cache=(direct_frames(panel),direct_frames(panel,False))
        train,future=cache
        vals=direct_predict(train,future,method,params)
        result=future[["day","sku","horizon"]].copy()
        result["prediction"]=vals
    else:
        rows=[]
        for sku in panel:
            s=panel[sku]
            for h,day in enumerate(future_days,1):
                if method=="weekday_mean":
                    val=seasonal_values(s,day,params["weeks"])
                elif method=="weekday_shrinkage":
                    w=params["weight"]
                    val=w*seasonal_values(s,day,params["weeks"])+(1-w)*float(s.tail(28).mean())
                elif method=="croston_sba":
                    val=croston_sba(s.values,params["alpha"])
                elif method=="tsb":
                    val=tsb(s.values,params["alpha"],params["beta"])
                elif method=="v1_selected":
                    # V1 recursively updates trailing 28-day mean with its own predictions.
                    history=s.tolist()
                    for _ in range(h):val=float(np.mean(history[-28:])); history.append(val)
                else:raise ValueError(method)
                rows.append({"day":day,"sku":str(sku),"horizon":h,"prediction":max(0.,val)})
        result=pd.DataFrame(rows)
    result["scale"]=result.sku.map(panel.tail(28).mean().clip(lower=1.))
    return result.sort_values(["day","sku"]).reset_index(drop=True)

def panel_data(data_dir=DATA):
    daily=pd.read_csv(data_dir/"sku_daily.csv",dtype={"sku":str},parse_dates=["day"])
    panel=daily.pivot(index="day",columns="sku",values="units").sort_index().sort_index(axis=1)
    if panel.isna().any().any():raise ValueError("Incomplete panel")
    return daily,panel

def phase_blocks(panel,origins,method_grid,phase):
    rows=[]
    for fold,origin in enumerate(origins,1):
        history=panel.loc[:origin]
        frame=(direct_frames(history),direct_frames(history,False)) if any(m.startswith("direct_") for m in method_grid) else None
        actual=panel.loc[origin+pd.Timedelta(days=1):origin+pd.Timedelta(days=H)].rename_axis(index="day",columns="sku").stack().rename("actual").reset_index()
        for method,variants in method_grid.items():
            for params in variants:
                p=predict(history,method,params,frame)
                p=p.merge(actual,on=["day","sku"],validate="one_to_one")
                assert len(p)==len(panel.columns)*H
                p["method"]=method;p["parameters"]=json.dumps(params,sort_keys=True)
                p["origin"]=origin;p["phase"]=phase;p["fold"]=fold
                rows.append(p)
        logging.info("%s fold %s/%s, origin %s",phase,fold,len(origins),origin.date())
    return pd.concat(rows,ignore_index=True)

def group_score(df,groups):
    rows=[]
    for key,part in df.groupby(groups,sort=True):
        key=key if isinstance(key,tuple) else (key,)
        rows.append(dict(zip(groups,key))|score(part.actual,part.prediction))
    return pd.DataFrame(rows)

def interval_threshold(scores,alpha=.1):
    """Finite-sample order statistic for normalized absolute residuals; descriptive
    rolling-time calibration, not an IID exchangeability guarantee."""
    s=np.sort(np.asarray(scores,float)); n=len(s)
    if not n:raise ValueError("No scores")
    rank=min(n,int(math.ceil((n+1)*(1-alpha))))
    return float(s[rank-1]),n,rank

def calibrate(cal):
    d=cal.copy();d["normalized_abs_error"]=(d.actual-d.prediction).abs()/d.scale
    rows=[]
    for h,g in d.groupby("horizon"):
        q,n,rank=interval_threshold(g.normalized_abs_error)
        rows.append({"horizon":int(h),"q90":q,"n_calibration":n,"rank":rank})
    return pd.DataFrame(rows)

def apply_intervals(frame,cal):
    result=frame.merge(cal,on="horizon",validate="many_to_one")
    radius=result.scale*result.q90
    result["lower"]=np.maximum(0.,result.prediction-radius)
    result["upper"]=result.prediction+radius
    if "actual" in result:
        result["covered"]=(result.actual>=result.lower)&(result.actual<=result.upper)
    return result

def diagnosis(panel,base):
    rows=[]
    for sku,s in panel.items():
        positive=s[s>0]
        adi=len(s)/len(positive) if len(positive) else float("inf")
        cv2=float((positive.std(ddof=0)/positive.mean())**2) if len(positive) else None
        cat=("lumpy" if cv2>=.49 else "intermittent") if adi>=1.32 else ("erratic" if cv2>=.49 else "smooth")
        b=base[base.sku==str(sku)]
        rows.append({"sku":str(sku),"days":len(s),"zero_days":int((s==0).sum()),"zero_pct":float((s==0).mean()*100),
                     "mean_daily_units":float(s.mean()),"positive_mean":float(positive.mean()),"adi":adi,"cv_squared":cv2,
                     "diagnostic_type":cat,"top_1pct_unit_share_pct":float(s.nlargest(max(1,math.ceil(len(s)*.01))).sum()/s.sum()*100),
                     "v1_holdout_wape_pct":score(b.actual,b.prediction)["wape_pct"]})
    sku=pd.DataFrame(rows)
    long=panel.rename_axis(index="day",columns="sku").stack().rename("units").reset_index()
    long["weekday"]=long.day.dt.dayofweek
    weekday=long.groupby("weekday").units.agg(mean_units="mean",zero_pct=lambda x:(x==0).mean()*100,n="size").reset_index()
    weekday["name"]=weekday.weekday.map(dict(enumerate(["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"])))
    b=base.copy();b["weekday"]=b.day.dt.dayofweek
    byday=group_score(b,["weekday"])
    return sku,weekday,byday

def run(data_dir=DATA,artifacts=ARTIFACTS,out=V2):
    daily,panel=panel_data(data_dir)
    v1run=json.loads((artifacts/"run.json").read_text())
    v1pred=pd.read_csv(artifacts/"backtest_predictions.csv",dtype={"sku":str},parse_dates=["day","origin"])
    base=v1pred[v1pred.model==v1run["selected_model"]].copy()
    valid0=pd.Timestamp(v1run["validation_start"])-pd.Timedelta(days=1)
    test0=pd.Timestamp(v1run["holdout_start"])-pd.Timedelta(days=1)
    tuning_origins=[valid0-pd.Timedelta(days=H*i) for i in range(4,0,-1)]
    selection_origins=[valid0+pd.Timedelta(days=H*i) for i in range(4)]
    calibration_origins=[valid0+pd.Timedelta(days=H*i) for i in (4,5)]
    holdout_origins=[test0+pd.Timedelta(days=H*i) for i in range(8)]
    tuning=phase_blocks(panel,tuning_origins,GRIDS,"tuning")
    tuned_metrics=group_score(tuning,["method","parameters"])
    choices={}
    for method,g in tuned_metrics.groupby("method"):
        best=g.sort_values(["wape_pct","parameters"]).iloc[0]
        choices[method]=json.loads(best.parameters)
    candidates={method:[params] for method,params in choices.items()}
    selection=phase_blocks(panel,selection_origins,candidates,"selection")
    def archived_base(origins,phase):
        b=base[base.origin.isin(origins)].copy()
        b["method"]="v1_selected";b["parameters"]="{}";b["phase"]=phase
        b["horizon"]=(b.day-b.origin).dt.days
        b["fold"]=b.origin.map({o:i+1 for i,o in enumerate(origins)})
        b["scale"]=[max(1.,float(panel.loc[:o,s].tail(28).mean())) for o,s in zip(b.origin,b.sku)]
        return b[["day","sku","horizon","prediction","scale","actual","method","parameters","origin","phase","fold"]]
    sel_full=pd.concat([selection,archived_base(selection_origins,"selection")],ignore_index=True)
    sel_metrics=group_score(sel_full,["phase","method","parameters"])
    # Choose on selection ONLY. Include frozen V1 selected method as a legitimate contender.
    selected=str(sel_metrics.sort_values(["wape_pct","method"]).iloc[0]["method"])
    chosen=choices.get(selected,{})
    logging.info("Selected before calibration/holdout scores: %s %s",selected,chosen)
    if selected=="v1_selected":cal_frame=archived_base(calibration_origins,"calibration")
    else:cal_frame=phase_blocks(panel,calibration_origins,{selected:[chosen]},"calibration")
    cal=calibrate(cal_frame)
    held=phase_blocks(panel,holdout_origins,candidates,"holdout")
    held_full=pd.concat([held,archived_base(holdout_origins,"holdout")],ignore_index=True)
    comp=pd.concat([sel_full,held_full],ignore_index=True)
    metrics=group_score(comp,["phase","method","parameters"])
    totals=comp.groupby(["phase","method","parameters","fold","sku"],as_index=False)[["actual","prediction"]].sum()
    weekly=group_score(totals,["phase","method","parameters"])
    sku_metrics=group_score(comp,["phase","method","sku"])
    chosen_held=held_full[held_full.method==selected].copy()
    intervals=apply_intervals(chosen_held,cal)
    coverage=pd.DataFrame([{"level":"overall","key":"all","n":len(intervals),"coverage_pct":100*intervals.covered.mean(),"mean_width":(intervals.upper-intervals.lower).mean()}]+
        [{"level":"sku","key":str(k),"n":len(g),"coverage_pct":100*g.covered.mean(),"mean_width":(g.upper-g.lower).mean()} for k,g in intervals.groupby("sku")]+
        [{"level":"horizon","key":str(k),"n":len(g),"coverage_pct":100*g.covered.mean(),"mean_width":(g.upper-g.lower).mean()} for k,g in intervals.groupby("horizon")])
    future=predict(panel,selected,chosen)
    frozen_future=pd.read_csv(artifacts/"future_forecast.csv",dtype={"sku":str},parse_dates=["day"]).rename(columns={"prediction":"v1_prediction"})
    future=apply_intervals(future,cal).merge(frozen_future[["day","sku","v1_prediction"]],on=["day","sku"],validate="one_to_one")
    future["method"]=selected
    explanations=[]
    for s,history in panel.items():
        row={"sku":str(s),"mean_28":float(history.tail(28).mean()),"zero_pct_28":float((history.tail(28)==0).mean()*100),
             "positive_mean_28":float(history.tail(28)[history.tail(28)>0].mean()) if (history.tail(28)>0).any() else 0.,
             "last_observed_units":float(history.iloc[-1]),"forecast_method":selected}
        explanations.append(row)
    sku_diag,weekday,original_errors=diagnosis(panel,base[base.phase=="holdout"])
    # Exact original baseline comparison receipt.
    orig_hold=base[base.phase=="holdout"]
    copied=held_full[held_full.method=="v1_selected"].sort_values(["day","sku"])
    ref=orig_hold.sort_values(["day","sku"])
    np.testing.assert_allclose(ref.actual,copied.actual,atol=0,rtol=0)
    np.testing.assert_allclose(ref.prediction,copied.prediction,atol=0,rtol=0)
    result={"version":"2.0","selected_method":selected,"selected_parameters":chosen,"tuning_method_choices":choices,
            "selection_metric":"pooled WAPE on first four original validation origins only",
            "tuning_origins":[str(o.date()) for o in tuning_origins],"selection_origins":[str(o.date()) for o in selection_origins],
            "calibration_origins":[str(o.date()) for o in calibration_origins],"holdout_origins":[str(o.date()) for o in holdout_origins],
            "data_sha256":digest(data_dir/"sku_daily.csv"),"v1_predictions_sha256":digest(artifacts/"backtest_predictions.csv"),
            "same_window_holdout":True,"v1_observed_before_v2_design":True,"nominal_interval_pct":90,
            "holdout_predictions_per_candidate":len(chosen_held), "v1_baseline_rows_exact":len(copied),
            "qualification":"Retrospective comparison on the exact previously evaluated V1 holdout; not a new independent test. No holdout outcomes were used by the automated tuning or selection pipeline.",
            "interval_qualification":"Horizon-specific normalized absolute residual order statistics from two later development folds; time-series exchangeability not guaranteed. Marginal pointwise coverage only."}
    out.mkdir(parents=True,exist_ok=True)
    for name,df in [("tuning_metrics",tuned_metrics),("comparison_predictions",comp),("comparison_metrics",metrics),("weekly_metrics",weekly),("sku_metrics",sku_metrics),("calibration_predictions",cal_frame),("interval_calibration",cal),("holdout_intervals",intervals),("coverage",coverage),("future",future),("explanations",pd.DataFrame(explanations)),("sku_diagnostics",sku_diag),("weekday_profile",weekday),("v1_weekday_errors",original_errors)]:
        df.to_csv(out/f"{name}.csv",index=False,date_format="%Y-%m-%d",float_format="%.10f")
    (out/"run.json").write_text(json.dumps(result,indent=2))
    logging.info("Daily comparison\n%s",metrics.to_string(index=False))
    logging.info("Coverage\n%s",coverage.iloc[0].to_string())
    return result,metrics

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    run()
