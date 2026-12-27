"""Read-only local FastAPI interface for forecast and inventory analysis."""
from fastapi import FastAPI,HTTPException,Query
from . import store,inventory
from .config import DB_PATH
app=FastAPI(title="DemandPulse AI",version="1.0.0",description="Historical retail demand proxy. Local demo; authenticated deployment not configured.")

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
