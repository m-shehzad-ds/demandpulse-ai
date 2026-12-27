from pathlib import Path
import numpy as np,pandas as pd,pytest
from demandpulse.advanced import croston_sba,tsb,direct_frames,predict,interval_threshold,calibrate,apply_intervals,score,GRIDS
from demandpulse.config import ARTIFACTS,DATA
from demandpulse.ingest import digest
from demandpulse import v2store,v2inventory,store,reports
from demandpulse.api import app
from fastapi.testclient import TestClient
V2=ARTIFACTS/"v2"
def test_croston_and_tsb_zero_history():
    assert croston_sba([0]*60,.15)==0
    assert tsb([0]*60,.1,.05)==0
    assert np.isclose(croston_sba([10]*60,.15),9.25)
    assert tsb([10]*60+[0]*30,.1,.15)<tsb([10]*60,.1,.15)
def test_direct_feature_cutoff_and_known_weekday():
    idx=pd.date_range("2020-01-01",periods=100)
    panel=pd.DataFrame({"10000":np.arange(100.)},index=idx)
    origin=idx[80]
    hist=panel.loc[:origin]
    future=direct_frames(hist,False)
    assert future.origin.eq(origin).all() and set(future.horizon)==set(range(1,8))
    assert future.day.min()==origin+pd.Timedelta(days=1)
    f=future.loc[future.horizon==7].iloc[0]
    assert np.isclose(f.weekday_mean_4,np.mean([80,73,66,59]))
    train=direct_frames(hist)
    assert train.day.max()<=origin
    assert ((train.day-train.origin).dt.days==train.horizon).all()
    changed=panel.copy();changed.loc[idx[81]:,:]=1e9
    pd.testing.assert_frame_equal(future,direct_frames(changed.loc[:origin],False))
def test_weekday_forecast_uses_only_past():
    idx=pd.date_range("2020-01-01",periods=84)
    p=pd.DataFrame({"1":idx.dayofweek.astype(float)},index=idx)
    f=predict(p,"weekday_mean",{"weeks":4})
    np.testing.assert_allclose(f.prediction,f.day.dt.dayofweek)
def test_interval_order_statistic_and_nonnegative():
    q,n,k=interval_threshold(np.arange(1,25))
    assert (q,n,k)==(23.,24,23)
    p=pd.DataFrame({"horizon":[1],"prediction":[2.],"scale":[3.],"actual":[0.]})
    c=pd.DataFrame({"horizon":[1],"q90":[1.]})
    f=apply_intervals(p,c)
    assert f.lower.iloc[0]==0 and f.upper.iloc[0]==5 and f.covered.iloc[0]
def test_tuning_and_selection_temporal_separation():
    r=store.metadata("run_v2")
    o=[[pd.Timestamp(x) for x in r[k]] for k in ("tuning_origins","selection_origins","calibration_origins","holdout_origins")]
    assert [len(x) for x in o]==[4,4,2,8]
    assert all(max(a)+pd.Timedelta(days=7)<=min(b) for a,b in zip(o,o[1:]))
    t=pd.read_csv(V2/"tuning_metrics.csv")
    assert len(t)==sum(map(len,GRIDS.values()))==17
    import json
    for method,g in t.groupby("method"):
        assert json.loads(g.sort_values(["wape_pct","parameters"]).iloc[0].parameters)==r["tuning_method_choices"][method]
    s=v2store.metrics("selection")
    assert s.iloc[0].method==r["selected_method"]=="croston_sba"
    assert r["v1_observed_before_v2_design"]
def test_same_holdout_exact_and_no_promotion():
    orig=pd.read_csv(ARTIFACTS/"backtest_predictions.csv",dtype={"sku":str})
    orig=orig[(orig.phase=="holdout")&(orig.model=="trailing_mean_28")].sort_values(["day","sku"])
    cp=pd.read_csv(V2/"comparison_predictions.csv",dtype={"sku":str})
    b=cp[(cp.phase=="holdout")&(cp.method=="v1_selected")].sort_values(["day","sku"])
    assert len(b)==672
    np.testing.assert_array_equal(orig.actual,b.actual)
    np.testing.assert_array_equal(orig.prediction,b.prediction)
    s=v2store.metrics("holdout")
    assert s.iloc[0].method=="weekday_shrinkage"
    assert s.loc[s.method=="croston_sba","wape_pct"].iloc[0]>s.loc[s.method=="v1_selected","wape_pct"].iloc[0]
    r=store.metadata("run_v2")
    assert r["v1_predictions_sha256"]==digest(ARTIFACTS/"backtest_predictions.csv")
    assert r["data_sha256"]==digest(DATA/"sku_daily.csv")
def test_all_v2_metrics_recomputed():
    p=pd.read_csv(V2/"comparison_predictions.csv")
    m=pd.read_csv(V2/"comparison_metrics.csv")
    assert p[p.phase=="holdout"].groupby("method").size().eq(672).all()
    for _,r in m.iterrows():
        g=p[(p.phase==r.phase)&(p.method==r.method)]
        for key,val in score(g.actual,g.prediction).items():assert np.isclose(val,r[key])
def test_calibration_reproduce_and_coverage():
    p=pd.read_csv(V2/"calibration_predictions.csv")
    assert p.method.unique().tolist()==["croston_sba"]
    cal=calibrate(p);stored=pd.read_csv(V2/"interval_calibration.csv")
    pd.testing.assert_frame_equal(cal,stored,check_exact=False,rtol=1e-8)
    assert cal.n_calibration.eq(24).all()
    f=pd.read_csv(V2/"holdout_intervals.csv")
    assert len(f)==672 and f.covered.sum()==630
    assert f.lower.ge(0).all() and f.prediction.between(f.lower,f.upper).all()
    assert np.isclose(100*f.covered.mean(),93.75)
def test_future_same_horizon_and_v1_incumbent():
    f=pd.read_csv(V2/"future.csv",dtype={"sku":str})
    assert len(f)==84 and f.groupby("sku").size().eq(7).all()
    old=pd.read_csv(ARTIFACTS/"future_forecast.csv",dtype={"sku":str})
    match=f.merge(old,on=["day","sku"])
    np.testing.assert_array_equal(match.v1_prediction,match.prediction_y)
    assert f.lower.ge(0).all() and f.prediction.between(f.lower,f.upper).all()
def test_inventory_scenario_pack_and_stress():
    s=v2inventory.compare(store.skus()[0],0,0,3,2,12,5,2.)
    for key in ("incumbent_v1","point","stress"):
        r=s[key];assert r["suggested_order_units"]%12==0 and r["triggered"]
        assert r["estimated_assumed_purchase_cost_gbp"]==2*r["suggested_order_units"]
    assert s["stress"]["suggested_order_units"]>=s["point"]["suggested_order_units"]
@pytest.mark.parametrize("args",[(-1,0,3,3,1,0,0),(0,0,7,1,1,0,0),(0,0,3,3,0,0,0),(0,0,3,3,1,0,-1)])
def test_inventory_invalid(args):
    with pytest.raises(ValueError):v2inventory.compare(store.skus()[0],*args)
def test_v2_api_routes_and_invalid():
    c=TestClient(app);sku=store.skus()[0]
    assert c.get("/v2/health").json()["version"]=="2.0"
    assert len(c.get(f"/v2/forecast/{sku}").json()["data"])==7
    assert len(c.get("/v2/metrics").json())==8
    assert c.get("/v2/metrics?phase=bad").status_code==422
    assert c.get("/v2/forecast/unknown").status_code==404
    assert c.get("/v2/uncertainty").status_code==200
    assert c.get(f"/v2/diagnostics/{sku}").status_code==200
    assert c.get("/v2/diagnostics/nope").status_code==404
    assert c.get(f"/v2/inventory/{sku}").status_code==200
    assert c.get(f"/v2/inventory/{sku}?lead=7&review=3").status_code==422
    assert c.get(f"/v2/inventory/{sku}?case_pack=0").status_code==422
    assert c.get("/v2/inventory/nope").status_code==404
    assert v2store.forecast("' OR 1=1 --").empty
def test_report_contains_provenance_and_incumbent():
    sku=store.skus()[0];o=v2inventory.compare(sku,0,0,3,3,1,0,1.)
    h=reports.render_report(sku=sku,scenario=o)
    assert "UCI Online Retail" in h and "Retrospective" in h and "V1 incumbent" in h
