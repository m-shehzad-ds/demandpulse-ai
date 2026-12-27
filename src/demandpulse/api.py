"""Read-only local FastAPI interface for forecast and inventory analysis."""
from fastapi import FastAPI,HTTPException,Query
from . import store,inventory
from .config import DB_PATH
app=FastAPI(title="DemandPulse AI 2.0",version="2.0.0",description="Historical retail demand proxy. Local demo; authenticated deployment not configured.")

@app.get("/health")
def health():
    try:
        run=store.metadata("run")
    except (FileNotFoundError,KeyError):
        raise HTTPException(503,"Build the database before starting")
    return {"status":"ok","version":"1.0.0","selected_model":run["selected_model"],"latest_observation":run["last_observed"]}
@app.get("/skus")
def get_skus():
    return store.skus()
@app.get("/forecast/{sku}")
def get_forecast(sku:str):
    f=store.forecast(sku)
    if f.empty: raise HTTPException(404,"Unknown SKU")
    return {"sku":sku,"data":f.to_dict("records")}
@app.get("/metrics")
def get_metrics(phase:str="holdout"):
    if phase not in ("validation","holdout"):raise HTTPException(422,"Unknown evaluation phase")
    return store.metrics(phase).to_dict("records")
@app.get("/inventory/{sku}")
def get_inventory(sku:str,on_hand:int=Query(100,ge=0,le=1000000),inbound:int=Query(0,ge=0,le=1000000),
                  lead_days:int=Query(3,ge=1,le=7),review_days:int=Query(3,ge=0,le=6),
                  service_level:float=Query(.95,ge=.5,le=.99)):
    try:
        return inventory.recommend(sku,on_hand,inbound,lead_days,review_days,service_level)
    except KeyError:raise HTTPException(404,"Unknown SKU")
    except ValueError as exc:raise HTTPException(422,str(exc))

# V2 routes coexist with original V1 read-only routes; no external order operations.
from . import v2store,v2inventory

@app.get("/v2/health")
def v2health():
    try:r=store.metadata("run_v2")
    except (FileNotFoundError,KeyError):raise HTTPException(503,"Build V2 database first")
    return {"status":"ok","version":"2.0","selected_method":r["selected_method"],"retrospective":True}

@app.get("/v2/forecast/{sku}")
def v2forecast(sku:str):
    data=v2store.forecast(sku)
    if data.empty:raise HTTPException(404,"Unknown SKU")
    return {"sku":sku,"data":data.to_dict("records"),"qualification":"Historical archive-end forecast with marginal uncertainty."}

@app.get("/v2/metrics")
def v2metrics(phase:str="holdout"):
    if phase not in ("selection","holdout"):raise HTTPException(422,"Unknown V2 scoring phase")
    return v2store.metrics(phase).to_dict("records")

@app.get("/v2/uncertainty")
def v2uncertainty():
    return {"nominal_pct":90,"coverage":v2store.rows("coverage").to_dict("records"),
            "qualification":"Empirical retrospective marginal coverage; not guaranteed."}

@app.get("/v2/diagnostics/{sku}")
def v2diagnostics(sku:str):
    d=v2store.rows("sku_diagnostics","WHERE sku=?",(sku,))
    if d.empty:raise HTTPException(404,"Unknown SKU")
    return d.to_dict("records")[0]

@app.get("/v2/inventory/{sku}")
def v2scenarios(sku:str,on_hand:int=Query(100,ge=0,le=1000000),inbound:int=Query(0,ge=0,le=1000000),
                lead:int=Query(3,ge=1,le=7),review:int=Query(3,ge=0,le=6),case_pack:int=Query(1,ge=1,le=1000),
                buffer:int=Query(0,ge=0,le=100000),unit_cost:float=Query(0,ge=0,le=100000)):
    try:return v2inventory.compare(sku,on_hand,inbound,lead,review,case_pack,buffer,unit_cost)
    except KeyError:raise HTTPException(404,"Unknown SKU")
    except ValueError as e:raise HTTPException(422,str(e))
