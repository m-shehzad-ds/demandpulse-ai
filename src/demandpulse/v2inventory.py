"""Scenario stress testing: point and pointwise upper-envelope demand vectors."""
import math
from . import v2store
from .config import DB_PATH
def scenario(point,upper,on_hand,inbound,lead,review,case_pack,buffer,unit_cost,mode):
    if len(point)!=len(upper) or not point or any(not math.isfinite(x) or x<0 for x in [*point,*upper,unit_cost]):
        raise ValueError("Invalid forecast or cost")
    if any(u<p for p,u in zip(point,upper)):raise ValueError("Upper envelope below point")
    vals=(on_hand,inbound,lead,review,case_pack,buffer)
    if any(not isinstance(x,int) or isinstance(x,bool) or x<0 for x in vals) or lead<1 or case_pack<1 or lead+review>len(point):
        raise ValueError("Invalid scenario inputs; lead + review must fit horizon")
    if mode not in ("point","upper_envelope"):raise ValueError("Unknown scenario")
    v=point if mode=="point" else upper
    position=on_hand+inbound
    lead_demand=sum(v[:lead]); planned=sum(v[:lead+review])
    rop=math.ceil(lead_demand+buffer); target=math.ceil(planned+buffer)
    gap=max(0,target-position) if position<=rop else 0
    order=math.ceil(gap/case_pack)*case_pack
    return {"demand_scenario":mode,"inventory_position":position,"lead_units":round(lead_demand,2),
            "target_demand":round(planned,2),"reorder_point":rop,"order_up_to":target,"triggered":position<=rop,
            "suggested_order_units":order,"case_pack":case_pack,"manual_buffer":buffer,
            "estimated_assumed_purchase_cost_gbp":round(order*unit_cost,2),"assumed_unit_cost_gbp":unit_cost,
            "qualification":"Hypothetical inputs; pointwise upper endpoints summed for stress testing, not a joint or cumulative probability guarantee."}
def compare(sku,on_hand,inbound,lead,review,case_pack,buffer,unit_cost,path=DB_PATH):
    f=v2store.forecast(sku,path)
    if f.empty:raise KeyError("Unknown SKU")
    p=f.prediction.tolist();u=f.upper.tolist()
    inc=f.v1_prediction.tolist()
    return {"sku":sku,"incumbent_v1":scenario(inc,inc,on_hand,inbound,lead,review,case_pack,buffer,unit_cost,"point"),"point":scenario(p,u,on_hand,inbound,lead,review,case_pack,buffer,unit_cost,"point"),
            "stress":scenario(p,u,on_hand,inbound,lead,review,case_pack,buffer,unit_cost,"upper_envelope")}
