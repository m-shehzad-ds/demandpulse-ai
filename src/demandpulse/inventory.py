"""Illustrative reorder policy; never implies actual stock or guaranteed service."""
import math
from statistics import NormalDist
from . import store
from .config import DB_PATH

def calculate(predictions,residual_sd,on_hand,inbound,lead_days,review_days,service_level):
    vals=list(map(float,predictions))
    if not vals or any(not math.isfinite(v) or v<0 for v in vals):
        raise ValueError("Forecast must be finite and nonnegative")
    if not math.isfinite(residual_sd) or residual_sd<0:
        raise ValueError("Invalid residual scale")
    if any(not isinstance(x,int) or isinstance(x,bool) or x<0 for x in (on_hand,inbound,review_days)) or not isinstance(lead_days,int) or isinstance(lead_days,bool) or lead_days<1:
        raise ValueError("Inventory inputs and days must be nonnegative integers; lead >=1")
    if not 0.5<=service_level<=0.99:
        raise ValueError("Service assumption must be 50%–99%")
    total_days=lead_days+review_days
    if total_days>len(vals):
        raise ValueError("Lead + review days exceeds forecast horizon")
    z=NormalDist().inv_cdf(service_level)
    safety_lead=z*residual_sd*math.sqrt(lead_days)
    safety_total=z*residual_sd*math.sqrt(total_days)
    lead_demand=sum(vals[:lead_days])
    reorder_point=math.ceil(lead_demand+safety_lead)
    target=math.ceil(sum(vals[:total_days])+safety_total)
    position=on_hand+inbound # no backorders included in this scenario
    order=max(0,target-position) if position<=reorder_point else 0
    return {"inventory_position":position,"lead_demand":round(lead_demand,2),
            "safety_stock_lead":round(safety_lead,2),"reorder_point":reorder_point,
            "order_up_to_target":target,"suggested_order_units":order,
            "reorder_triggered":position<=reorder_point,"lead_days":lead_days,
            "review_days":review_days,"service_level_assumption":service_level,
            "assumption":"Hypothetical stock and normal independent validation residuals; not calibrated fill rate. No cost or supplier claim."}

def recommend(sku,on_hand,inbound,lead_days,review_days,service_level,path=DB_PATH):
    f=store.forecast(sku,path)
    resid=store.query("SELECT residual_sd FROM residual WHERE sku=?",(sku,),path)
    if f.empty or resid.empty:
        raise KeyError("Unknown SKU")
    return {"sku":sku}|calculate(f.prediction.tolist(),float(resid.residual_sd.iloc[0]),on_hand,inbound,lead_days,review_days,service_level)
