from pathlib import Path
import sqlite3,json
import numpy as np,pandas as pd,pytest
from fastapi.testclient import TestClient
from demandpulse import store
from demandpulse.api import app
from demandpulse.config import DB_PATH,ARTIFACTS,DATA
from demandpulse.ingest import digest
from demandpulse.forecast import score

def test_cohort_and_integrity():
    p=store.metadata("provenance")
    df=pd.read_csv(DATA/"sku_daily.csv")
    assert df.shape[0]==p["daily_rows"] and df.sku.nunique()==12
    assert not df.duplicated(["day","sku"]).any()
    assert df.units.ge(0).all() and set(df.columns)=={"day","sku","units","gross_revenue_gbp"}
    assert p["aggregated_csv_sha256"]==digest(DATA/"sku_daily.csv")
    with store.readonly() as con:
        assert con.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        with pytest.raises(sqlite3.OperationalError):
            con.execute("DELETE FROM daily")
def test_validation_model_choice():
    run=store.metadata("run")
    assert run["selected_model"]==store.metrics("validation").iloc[0]["model"]
def test_rolling_boundaries():
    b=pd.read_csv(ARTIFACTS/"backtest_predictions.csv")
    b.day=pd.to_datetime(b.day);b.origin=pd.to_datetime(b.origin)
    gaps=(b.day-b.origin).dt.days
    assert gaps.min()==1 and gaps.max()==7
    run=store.metadata("run")
    assert b[b.phase=="validation"].day.max()<pd.Timestamp(run["holdout_start"])
    assert b[b.phase=="holdout"].day.min()==pd.Timestamp(run["holdout_start"])
    assert b[b.phase=="holdout"].groupby("model").size().eq(7*8*12).all()
    assert b[b.phase=="validation"].groupby("model").size().eq(7*6*12).all()
def test_metrics_recalculate():
    b=pd.read_csv(ARTIFACTS/"backtest_predictions.csv")
    m=pd.read_csv(ARTIFACTS/"metrics.csv")
    for _,r in m.iterrows():
        rows=b[(b.model==r.model)&(b.phase==r.phase)]
        s=score(rows.actual,rows.prediction)
        for k in ["mae","rmse","wape_pct","bias_pct"]:
            assert np.isclose(s[k],r[k])
def test_api_health_skus():
    c=TestClient(app)
    assert c.get("/health").json()["status"]=="ok"
    assert len(c.get("/skus").json())==12
def test_api_forecast_and_validation():
    c=TestClient(app); sku=store.skus()[0]
    assert len(c.get(f"/forecast/{sku}").json()["data"])==7
    assert c.get("/forecast/unknown").status_code==404
    assert c.get("/metrics?phase=bad").status_code==422
    assert c.get("/metrics").status_code==200
    assert c.get(f"/inventory/{sku}?on_hand=1&lead_days=3&review_days=2").status_code==200
    assert c.get(f"/inventory/{sku}?on_hand=-1").status_code==422
    assert c.get(f"/inventory/{sku}?lead_days=7&review_days=1").status_code==422
def test_parameterized_search():
    assert store.forecast("' OR 1=1 --").empty

def test_weekly_metrics():
    b=pd.read_csv(ARTIFACTS/"backtest_predictions.csv")
    groups=b.groupby(["phase","model","fold","sku"])[["actual","prediction"]].sum().reset_index()
    w=pd.read_csv(ARTIFACTS/"weekly_metrics.csv")
    for _,r in w.iterrows():
        g=groups[(groups.phase==r.phase)&(groups.model==r.model)]
        assert np.isclose(score(g.actual,g.prediction)["wape_pct"],r.wape_pct)
