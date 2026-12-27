"""DemandPulse AI 2.0 local research and inventory scenario workbench."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import numpy as np,pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from demandpulse import store,v2store,v2inventory,reports
from demandpulse.advanced import NAMES
from demandpulse.config import DB_PATH

st.set_page_config(page_title="DemandPulse AI 2.0",page_icon="📈",layout="wide",initial_sidebar_state="auto")
TEAL="#0C8F91";DARK="#14334F";BLUE="#386EB7";GOLD="#D08B35";GRAY="#9FB2C7";PURPLE="#8263AD"
st.markdown("""<style>
[data-testid="stMetric"]{background:#fff;border:1px solid #dbe5ed;border-radius:13px;padding:14px 16px;min-height:95px}
[data-testid="stMetricLabel"]{font-size:.85rem}
[data-testid="stSidebar"]{border-right:1px solid #dbe5ed}
.hero{background:linear-gradient(120deg,#102E50 0%,#176875 100%);padding:23px 28px;border-radius:16px;color:#fff;margin-bottom:14px}
.hero h1{color:#fff;font-size:1.95rem;line-height:1.12;margin:0 0 8px;padding:0}
.hero p{margin:0;color:#e8f6ff}.stCaption{color:#40566b}
</style>""",unsafe_allow_html=True)
def header(title,subtitle):
    st.markdown(f'<div class="hero"><div style="font-size:.73rem;letter-spacing:.15em;font-weight:700;color:#C1E9E6">DEMANDPULSE 2.0 &nbsp;·&nbsp; RETROSPECTIVE RESEARCH WORKBENCH</div><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)
def chart(fig,height=330):
    fig.update_layout(height=height,margin=dict(l=24,r=18,t=28,b=16),paper_bgcolor="#ffffff",plot_bgcolor="#ffffff",
                      font=dict(color=DARK,size=12),legend=dict(orientation="h",y=1.15))
    fig.update_xaxes(showgrid=False);fig.update_yaxes(gridcolor="#e7edf4")
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False,"responsive":True})
def table(d):st.dataframe(d,hide_index=True,width="stretch")
def label(m):return NAMES.get(m,m)
def interval_plot(frame,actual=False):
    f=go.Figure()
    f.add_scatter(x=frame.day,y=frame.upper,name="Upper envelope",line=dict(width=0),showlegend=False)
    f.add_scatter(x=frame.day,y=frame.lower,name="Nominal 90% band",fill="tonexty",fillcolor="rgba(12,143,145,.18)",line=dict(width=0))
    f.add_scatter(x=frame.day,y=frame.prediction,name="Selected forecast",line=dict(color=TEAL,width=2.5))
    if actual:f.add_scatter(x=frame.day,y=frame.actual,name="Observed",line=dict(color=BLUE,width=2))
    else:f.add_scatter(x=frame.day,y=frame.v1_prediction,name="Frozen V1 forecast",line=dict(color=GOLD,dash="dash"))
    return f
if not DB_PATH.exists():
    st.error("Initial setup required: run python -m demandpulse.v2store with PYTHONPATH=src")
    st.stop()
try:run=store.metadata("run_v2")
except KeyError:
    st.error("V2 database missing; rebuild with python -m demandpulse.v2store.")
    st.stop()
prov=store.metadata("provenance");skus=store.skus();chosen=run["selected_method"];selected_name=label(chosen)
held=v2store.metrics("holdout");sel=held[held.method==chosen].iloc[0];base=held[held.method=="v1_selected"].iloc[0];coverage=v2store.rows("coverage","WHERE level='overall'").iloc[0]
with st.sidebar:
    st.title("DemandPulse AI 2.0")
    st.caption("FORECAST • UNCERTAINTY • STOCK")
    page=st.radio("Workspace",["Overview","Demand diagnostics","Product forecast","Model comparison","Uncertainty","Inventory scenarios","Data lineage"])
    st.divider()
    st.caption("HISTORICAL DATA")
    st.write(f"{prov['start']} – {prov['end']}")
    st.caption("Retrospective research, no current data or live ordering")
    st.write("Python · scikit-learn · SQLite · Plotly · FastAPI")
if page=="Overview":
    header("Forecasting with honest evidence","A Version 2 research upgrade: intermittent demand, direct prediction, calibrated uncertainty and transparent stock scenarios.")
    a,b,c,d=st.columns(4)
    a.metric("Training-selected SKUs",len(skus));b.metric("V1 holdout WAPE",f"{base.wape_pct:.2f}%")
    c.metric("V2 selected holdout WAPE",f"{sel.wape_pct:.2f}%",f"{sel.wape_pct-base.wape_pct:+.2f} pp",delta_color="inverse")
    d.metric("Empirical 90% band coverage",f"{coverage.coverage_pct:.2f}%")
    st.warning(f"Development selected **{selected_name}**. It scored worse than frozen V1 on the reused holdout. V1 remains the conservative incumbent, not production-approved. Other methods are exploratory comparisons, not promoted from test results.")
    l,r=st.columns([1.3,1])
    with l:
        st.subheader("Observed sales by week")
        tr=store.query("SELECT day,SUM(units) units FROM daily GROUP BY day ORDER BY day")
        tr["day"]=pd.to_datetime(tr.day);tr=tr.set_index("day").resample("W-MON",label="left",closed="left").units.sum().reset_index()
        chart(go.Figure(go.Scatter(x=tr.day,y=tr.units,line=dict(color=TEAL,width=2.3),fill="tozeroy",name="Historical units")),340)
    with r:
        st.subheader("Same-window comparison")
        m=held.sort_values("wape_pct",ascending=False)
        fig=go.Figure(go.Bar(x=m.wape_pct,y=m.method.map(label),orientation="h",marker_color=[GOLD if x=="v1_selected" else TEAL if x==chosen else GRAY for x in m.method]))
        fig.update_xaxes(title="Daily WAPE (%)")
        chart(fig,340)
    st.caption("All results use an already-seen historical V1 holdout: retrospective evidence only, not an independent future test or current-store performance.")
    st.download_button("Download V2 analytical report",reports.render_report(),"demandpulse_v2_report.html","text/html",on_click="ignore")
elif page=="Demand diagnostics":
    header("Why was forecasting difficult?","Zero-sale days, bulk purchases and irregular positive sizes explain the limitations of observed sales prediction.")
    diag=v2store.rows("sku_diagnostics")
    wd=v2store.rows("weekday_profile","ORDER BY weekday")
    a,b,c=st.columns(3)
    a.metric("Zero-recorded-sale rows",f"{diag.zero_days.sum():,} / {diag.days.sum():,}")
    b.metric("Saturday zero-share",f"{wd.loc[wd.weekday==5,'zero_pct'].iloc[0]:.0f}%")
    c.metric("Lumpy SKU codes",int((diag.diagnostic_type=="lumpy").sum()))
    l,r=st.columns(2)
    with l:
        st.subheader("Recorded zero share by weekday")
        chart(go.Figure(go.Bar(x=wd.name,y=wd.zero_pct,marker_color=TEAL)),325)
    with r:
        st.subheader("Variability and intermittency")
        fig=px.scatter(diag,x="adi",y="cv_squared",color="diagnostic_type",hover_name="sku",
                       labels={"adi":"Average demand interval (days)","cv_squared":"Squared CV of positive sizes"},
                       color_discrete_sequence=[BLUE,GOLD])
        fig.update_yaxes(type="log")
        chart(fig,325)
    st.subheader("Product-level diagnostic table")
    table(diag[["sku","zero_pct","adi","cv_squared","diagnostic_type","top_1pct_unit_share_pct","v1_holdout_wape_pct"]].round(2))
    st.caption("Conventional ADI/CV² group thresholds 1.32/0.49 are descriptive. Computed after the experiment on the full historical window, not model-selection data. Zero sales may reflect closures, unavailable stock or zero demand.")
    st.download_button("Download diagnostics CSV",diag.to_csv(index=False),"demandpulse_v2_diagnostics.csv","text/csv",on_click="ignore")
elif page=="Product forecast":
    header("Explain product forecasts","Replay the archive-end seven-day point forecast alongside frozen V1 and the calibrated marginal interval.")
    sku=st.selectbox("Product SKU",skus)
    f=v2store.forecast(sku);e=v2store.explanation(sku).iloc[0];h=store.daily(sku).tail(56)
    a,b,c=st.columns(3)
    a.metric("V2 research next 7 days",f"{f.prediction.sum():,.0f} units")
    b.metric("V1 incumbent next 7 days",f"{f.v1_prediction.sum():,.0f} units")
    c.metric("Last 28 days with zero sales",f"{e.zero_pct_28:.1f}%")
    l,r=st.columns([1.2,1])
    with l:
        st.subheader("Last 56 observed days")
        chart(go.Figure(go.Scatter(x=h.day,y=h.units,line=dict(color=BLUE),name="Observed units")),335)
    with r:
        st.subheader("V2 research forecast and interval")
        chart(interval_plot(f),335)
    st.write(f"Method: **{selected_name}** · prior 28-day mean {e.mean_28:.1f} units · last observation {e.last_observed_units:.0f} · positive-sale day mean {e.positive_mean_28:.1f}.")
    if chosen=="croston_sba":st.info("Croston-SBA separately smooths positive sale sizes and time between positive events, then applies a bias-adjusted rate. A flat expected rate is not a claim of equal daily actual sales; weekday effects are not modelled by this chosen baseline.")
    else:st.info("These are observed-history features and the selected algorithm, not causal feature attributions.")
    table(f[["day","prediction","lower","upper","v1_prediction"]].round(2))
    a,b=st.columns(2)
    a.download_button("Download V2 SKU forecast CSV",f.to_csv(index=False),f"demandpulse_v2_{sku}.csv","text/csv",on_click="ignore")
    b.download_button("Download product report",reports.render_report(sku=sku),f"demandpulse_v2_{sku}.html","text/html",on_click="ignore")
elif page=="Model comparison":
    header("A fair model comparison","Pre-validation parameter tuning, development-only selection and the same frozen historical holdout.")
    phase=st.radio("Scoring period",["Retrospective holdout","Development selection"],horizontal=True)
    phase="holdout" if phase=="Retrospective holdout" else "selection"
    m=v2store.metrics(phase);a=m[m.method==chosen].iloc[0];b=m[m.method=="v1_selected"].iloc[0]
    weekly=v2store.rows("weekly_metrics","WHERE phase=?",(phase,))
    w=weekly[weekly.method==chosen].iloc[0]
    a1,a2,a3=st.columns(3)
    a1.metric("Selected daily WAPE",f"{a.wape_pct:.2f}%");a2.metric("V1 daily WAPE",f"{b.wape_pct:.2f}%");a3.metric("Selected 7-day total WAPE",f"{w.wape_pct:.2f}%")
    l,r=st.columns([1,1.1])
    with l:
        st.subheader("Pooled daily error")
        msort=m.sort_values("wape_pct",ascending=False)
        fig=go.Figure(go.Bar(x=msort.wape_pct,y=msort.method.map(label),orientation="h",marker_color=[TEAL if k==chosen else GOLD if k=="v1_selected" else GRAY for k in msort.method]))
        fig.update_xaxes(title="WAPE (%)")
        chart(fig,360)
    with r:
        st.subheader("Replay a product")
        sku=st.selectbox("Replay SKU",skus);method=st.selectbox("Model",m.method.tolist(),format_func=label,index=m.method.tolist().index(chosen))
        replay=v2store.replay(phase,method,sku)
        chart(go.Figure([go.Scatter(x=replay.day,y=replay.actual,name="Observed",line=dict(color=BLUE)),go.Scatter(x=replay.day,y=replay.prediction,name="Prediction",line=dict(color=TEAL,dash="dash"))]),300)
    table(m.assign(model=m.method.map(label))[["model","mae","rmse","wape_pct","bias_pct","n"]].round(2))
    st.warning("The holdout was previously examined for V1. New candidates' holdout scores are retrospective only. V1 remains the conservative incumbent; V2 research candidate stays frozen even when another candidate looks better here.")
    with st.expander("Tuning table · pre-validation only"):
        table(v2store.rows("tuning_metrics").round(3))
    st.download_button("Download model comparison",m.to_csv(index=False),"demandpulse_v2_comparison.csv","text/csv",on_click="ignore")
elif page=="Uncertainty":
    header("Measure uncertainty, not confidence alone","Nominal 90% marginal intervals are calibrated on later development folds, evaluated on historical holdout.")
    a,b,c=st.columns(3)
    a.metric("Nominal target","90%");b.metric("Empirical coverage",f"{coverage.coverage_pct:.2f}%");c.metric("Mean interval width",f"{coverage.mean_width:.1f} units")
    l,r=st.columns([1,1.2])
    with l:
        st.subheader("Coverage by forecast horizon")
        cdf=v2store.rows("coverage","WHERE level='horizon'")
        fig=go.Figure(go.Bar(x=cdf.key.astype(str),y=cdf.coverage_pct,marker_color=TEAL))
        fig.add_hline(y=90,line_color=GOLD,line_dash="dash",annotation_text="90%")
        fig.update_yaxes(range=[0,102],title="Covered (%)")
        chart(fig,335)
    with r:
        st.subheader("Product interval replay")
        sku=st.selectbox("Interval SKU",skus)
        f=v2store.intervals(sku)
        chart(interval_plot(f,True),335)
    st.warning("Wide intervals can cover many outcomes without being useful. Coverage is marginal per SKU/day, not a guarantee for seven-day totals, new products or current sales. Two calibration folds provide only 24 residual scores per horizon.")
    table(v2store.rows("coverage","WHERE level='sku'").round(2))
    st.download_button("Download coverage CSV",v2store.rows("coverage").to_csv(index=False),"demandpulse_v2_coverage.csv","text/csv",on_click="ignore")
elif page=="Inventory scenarios":
    header("Stress-test replenishment choices","Compare the V1 incumbent point forecast with V2 experimental point and upper stress scenarios; no orders are placed.")
    sku=st.selectbox("Inventory SKU",skus)
    a,b,c=st.columns(3)
    on=a.number_input("On-hand units",0,1000000,100,step=10);inbound=b.number_input("Inbound units",0,1000000,0,step=10)
    buffer=c.number_input("Manual safety buffer (units)",0,100000,0,step=10)
    a,b,c,d=st.columns(4)
    lead=a.slider("Lead time (days)",1,7,3)
    review=b.selectbox("Review window (days)",list(range(0,8-lead)),index=min(3,7-lead))
    pack=c.number_input("Case pack units",1,1000,1)
    cost=d.number_input("Assumed unit cost (£)",0.,100000.,0.,step=0.5)
    out=v2inventory.compare(sku,int(on),int(inbound),lead,review,int(pack),int(buffer),float(cost))
    a,b,c,d=st.columns(4)
    a.metric("Inventory position",out["point"]["inventory_position"])
    b.metric("V1 incumbent order",f"{out['incumbent_v1']['suggested_order_units']:,} units")
    c.metric("V2 point scenario",f"{out['point']['suggested_order_units']:,} units")
    d.metric("V2 upper stress",f"{out['stress']['suggested_order_units']:,} units")
    t=pd.DataFrame([{"candidate":"V1 incumbent",**out["incumbent_v1"]},{"candidate":"V2 experimental point",**out["point"]},{"candidate":"V2 experimental stress",**out["stress"]}])
    st.subheader("Compare assumptions")
    table(t[["candidate","lead_units","target_demand","reorder_point","order_up_to","triggered","suggested_order_units","estimated_assumed_purchase_cost_gbp"]].rename(columns={"candidate":"Scenario","lead_units":"Lead demand","target_demand":"Total demand","reorder_point":"Reorder point","order_up_to":"Target","triggered":"Trigger","suggested_order_units":"Order units","estimated_assumed_purchase_cost_gbp":"Assumed cost (£)"}))
    st.caption("Reorder point = ceil(lead demand + manual buffer). Order-up-to = ceil(lead + review demand + buffer). When inventory position ≤ reorder point, round required quantity upward to case packs.")
    st.warning("The summed upper marginal endpoints are a stress envelope, not a calibrated joint lead-time bound, stock optimization or service guarantee. No actual cost, stock or orders are involved.")
    a,b=st.columns(2)
    a.download_button("Download scenario CSV",t.to_csv(index=False),f"demandpulse_v2_{sku}_scenario.csv","text/csv",on_click="ignore")
    b.download_button("Download inventory analytical report",reports.render_report(sku=sku,scenario=out),f"demandpulse_v2_{sku}_scenario.html","text/html",on_click="ignore")
else:
    header("Trace the experiment","Original Version 1 artifacts are frozen; all V2 outputs use the identical licensed aggregate.")
    a,b,c=st.columns(3);a.metric("Source rows",f"{prov['raw_rows']:,}");b.metric("SKU-day rows",f"{prov['daily_rows']:,}");c.metric("Exact V1 test rows",run["v1_baseline_rows_exact"])
    st.markdown("**Source:** Daqing Chen (2015), [UCI Online Retail](https://doi.org/10.24432/C5BW33), CC BY 4.0. Raw transactions/customer IDs excluded.")
    st.subheader("Time-aware research stages")
    table(pd.DataFrame([{"Stage":key.replace("_origins","").title(),"First origin":run[key][0],"Last origin":run[key][-1],"Seven-day blocks":len(run[key])}
                       for key in ["tuning_origins","selection_origins","calibration_origins","holdout_origins"]]))
    st.write(run["qualification"])
    st.write(run["interval_qualification"])
    st.info("Observed positive sales are a proxy, not latent demand. Cancellation/returns excluded; no recent sales, available inventory or supplier evidence.")
    with st.expander("Verified data provenance"):st.json(prov)
    with st.expander("Complete V2 run receipt"):st.json(run)
    st.download_button("Download V2 research receipt",__import__("json").dumps(run,indent=2),"demandpulse_v2_run.json","application/json",on_click="ignore")
