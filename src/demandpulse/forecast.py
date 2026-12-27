"""Recursive seven-day forecasting. All lag features strictly precede targets."""
import argparse
import json
import logging
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from .config import DATA, ARTIFACTS, HORIZON, VALID_FOLDS, TEST_FOLDS, RANDOM_STATE
from .ingest import cohort_dates, digest

MODELS = ["last_value","seasonal_naive","trailing_mean_28","ridge","hist_gradient_boosting"]
NUM = ["weekday_sin","weekday_cos","month_sin","month_cos","day_index","lag_1","lag_7","lag_14","lag_28","mean_7","mean_14","mean_28","std_28"]

def features(history, day, sku, earliest):
    if len(history) < 28: raise ValueError("Need at least 28 historical days")
    h = np.asarray(history, dtype=float)
    day=pd.Timestamp(day)
    w=2*np.pi*day.dayofweek/7
    m=2*np.pi*(day.month-1)/12
    return {"sku":str(sku), "weekday_sin":np.sin(w),"weekday_cos":np.cos(w),
            "month_sin":np.sin(m),"month_cos":np.cos(m),"day_index":(day-earliest).days,
            "lag_1":h[-1],"lag_7":h[-7],"lag_14":h[-14],"lag_28":h[-28],
            "mean_7":h[-7:].mean(),"mean_14":h[-14:].mean(),"mean_28":h[-28:].mean(),"std_28":h[-28:].std()}

def training_frame(panel):
    rows,y = [],[]
    earliest=panel.index[0]
    for sku in panel.columns:
        vals=panel[sku].values
        for i in range(28,len(vals)):
            rows.append(features(vals[:i], panel.index[i], sku, earliest))
            y.append(vals[i])
    return pd.DataFrame(rows),np.array(y)

def train(panel, kind):
    if kind not in MODELS:
        raise ValueError("Unsupported model")
    if kind not in ("ridge","hist_gradient_boosting"):
        return None
    X,y=training_frame(panel)
    prep=ColumnTransformer([("sku",OneHotEncoder(handle_unknown="ignore", sparse_output=False),["sku"]),
                            ("numeric",StandardScaler() if kind=="ridge" else "passthrough", NUM)])
    estimator=Ridge(alpha=10.0) if kind=="ridge" else HistGradientBoostingRegressor(
        max_iter=100,max_leaf_nodes=15,min_samples_leaf=25,l2_regularization=5.0,
        early_stopping=False,random_state=RANDOM_STATE)
    return make_pipeline(prep,estimator).fit(X,y)

def predict_block(panel,kind,horizon=HORIZON):
    estimator=train(panel,kind)
    histories={s:panel[s].values.astype(float).tolist() for s in panel.columns}
    days=pd.date_range(panel.index[-1]+pd.Timedelta(days=1), periods=horizon)
    rows=[]
    for day in days:
        if estimator is not None:
            X=pd.DataFrame([features(histories[s],day,s,panel.index[0]) for s in panel.columns])
            values=estimator.predict(X)
        elif kind=="last_value":
            values=[histories[s][-1] for s in panel.columns]
        elif kind=="seasonal_naive":
            values=[histories[s][-7] for s in panel.columns]
        else:
            values=[np.mean(histories[s][-28:]) for s in panel.columns]
        for sku,value in zip(panel.columns,values):
            yhat=float(max(0.,value))
            histories[sku].append(yhat)
            rows.append({"day":day,"sku":str(sku),"prediction":yhat})
    return pd.DataFrame(rows)

def score(actual,pred):
    a=np.asarray(actual,float); p=np.asarray(pred,float)
    err=a-p
    return {"mae":float(np.mean(np.abs(err))),"rmse":float(np.sqrt(np.mean(err**2))),
            "wape_pct":float(np.abs(err).sum()/a.sum()*100) if a.sum()>0 else None,
            "bias_pct":float((p-a).sum()/a.sum()*100) if a.sum()>0 else None, "n":len(a)}

def backtest(panel,start,fold_count,phase):
    result=[]
    for fold in range(fold_count):
        first=start+pd.Timedelta(days=fold*HORIZON)
        origin=first-pd.Timedelta(days=1)
        history=panel.loc[:origin]
        expected=(panel.loc[first:first+pd.Timedelta(days=HORIZON-1)]
                  .rename_axis(index="day",columns="sku").stack().rename("actual").reset_index())
        for kind in MODELS:
            predictions=predict_block(history,kind)
            block=predictions.merge(expected,on=["day","sku"],validate="one_to_one")
            if len(block)!=HORIZON*len(panel.columns): raise ValueError("Incomplete backtest")
            block["origin"]=origin
            block["phase"]=phase
            block["fold"]=fold+1
            block["model"]=kind
            result.append(block)
        logging.info("%s fold %s/%s at origin %s",phase,fold+1,fold_count,origin.date())
    return pd.concat(result,ignore_index=True)

def summarize_predictions(predictions, groups):
    rows=[]
    for key,df in predictions.groupby(groups,sort=True):
        if not isinstance(key,tuple):key=(key,)
        rows.append(dict(zip(groups,key))|score(df.actual,df.prediction))
    return pd.DataFrame(rows)

def run(data_dir=DATA, artifacts=ARTIFACTS):
    df=pd.read_csv(data_dir/"sku_daily.csv",dtype={"sku":str},parse_dates=["day"])
    if df.duplicated(["day","sku"]).any() or df.units.lt(0).any():
        raise ValueError("Invalid cohort data")
    panel=df.pivot(index="day",columns="sku",values="units").sort_index().sort_index(axis=1)
    if panel.isna().any().any() or len(panel)!=len(pd.date_range(panel.index[0],panel.index[-1])):
        raise ValueError("Daily panel must be complete")
    valid_start,test_start=cohort_dates(panel.index[-1])
    # All validation folds evaluated first; model choice frozen before holdout.
    val=backtest(panel,valid_start,VALID_FOLDS,"validation")
    val_metrics=summarize_predictions(val,["model"])
    selected=val_metrics.sort_values(["wape_pct","model"]).iloc[0]["model"]
    logging.info("Validation-selected model: %s",selected)
    held=backtest(panel,test_start,TEST_FOLDS,"holdout")
    predictions=pd.concat([val,held],ignore_index=True)
    metrics=summarize_predictions(predictions,["phase","model"])
    sku_metrics=summarize_predictions(predictions,["phase","model","sku"])
    fold_metrics=summarize_predictions(predictions,["phase","model","fold"])
    # Secondary descriptive metric: aggregate each already-frozen SKU/origin block.
    weekly=predictions.groupby(["phase","model","fold","sku"],as_index=False)[["actual","prediction"]].sum()
    weekly_metrics=summarize_predictions(weekly,["phase","model"])
    future=predict_block(panel,selected)
    future["model"]=selected
    chosen_val=val[val.model==selected].copy()
    chosen_val["error"]=chosen_val.actual-chosen_val.prediction
    residuals=chosen_val.groupby("sku",as_index=False).error.agg(residual_sd="std",residual_count="size")
    artifacts.mkdir(parents=True,exist_ok=True)
    for name,table in [("backtest_predictions",predictions),("metrics",metrics),("sku_metrics",sku_metrics),
                       ("fold_metrics",fold_metrics),("weekly_metrics",weekly_metrics),("future_forecast",future),("validation_residuals",residuals)]:
        table.to_csv(artifacts/f"{name}.csv",index=False,date_format="%Y-%m-%d",float_format="%.10f")
    run_info={"selected_model":selected,"selection_metric":"minimum validation pooled WAPE",
              "forecast_target":"daily observed positive units sold", "horizon_days":HORIZON,
              "validation_folds":VALID_FOLDS,"holdout_folds":TEST_FOLDS,
              "validation_start":str(valid_start.date()),"holdout_start":str(test_start.date()),
              "last_observed":str(panel.index[-1].date()), "forecast_start":str(future.day.min().date()),
              "forecast_end":str(future.day.max().date()),"n_skus":len(panel.columns),
              "evaluation_rows_per_model_holdout":HORIZON*TEST_FOLDS*len(panel.columns),
              "cohort_sha256":digest(data_dir/"sku_daily.csv"),"random_state":RANDOM_STATE,
              "limitations":["Rolling holdout uses newly observed history after each origin, not a single fixed 56-day forecast.",
                             "Only validation selects the operational model; holdout candidate scores descriptive.",
                             "Zero recorded sales are not verified true zero demand; no stockout/promotion/calendar closure information."]}
    (artifacts/"run.json").write_text(json.dumps(run_info,indent=2),encoding="utf-8")
    logging.info("Metrics:\n%s",metrics.to_string(index=False))
    return run_info,metrics

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    run()
