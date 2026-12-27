"""Run: PYTHONPATH=src python -m streamlit run dashboard/app.py"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from demandpulse import store,inventory
from demandpulse.config import DB_PATH

st.set_page_config(page_title="DemandPulse AI",page_icon="📈",layout="wide",
                   initial_sidebar_state="auto")
ACCENT="#0C8F91"; DARK="#17283D"; GOLD="#DB9338"; BLUE="#386EB7"
st.markdown("""<style>
[data-testid="stMetric"]{background:#fff;border:1px solid #dbe5ed;border-radius:12px;padding:16px 18px;min-height:100px}
[data-testid="stMetricLabel"]{font-size:0.88rem}
[data-testid="stSidebar"]{border-right:1px solid #dbe5ed}
.hero{background:linear-gradient(125deg,#123250,#176675);padding:24px 28px;border-radius:17px;color:#fff;margin-bottom:16px}
.hero h1{color:#fff;font-size:2rem;line-height:1.12;margin:0 0 8px;padding:0}
.hero p{margin:0;color:#e5f4ff}.section-label{font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:.72rem;color:#0b7476}
.stCaption{color:#41556a}
</style>""",unsafe_allow_html=True)

def chart(fig,height=350):
    fig.update_layout(height=height,margin=dict(l=25,r=20,t=25,b=12),
                      paper_bgcolor="#FFFFFF",plot_bgcolor="#FFFFFF",
                      font=dict(color=DARK,size=12),legend=dict(orientation="h",y=1.12))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#E7EEF4")
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False,"responsive":True})
def header(title,summary):
    st.markdown(f'<div class="hero"><div style="font-size:.73rem;letter-spacing:.16em;font-weight:700;color:#c0e6e6">DEMANDPULSE AI &nbsp;·&nbsp; HISTORICAL RETAIL INTELLIGENCE</div><h1>{title}</h1><p>{summary}</p></div>',unsafe_allow_html=True)

if not DB_PATH.exists():
    st.error("Initial setup required: run python -m demandpulse.store with PYTHONPATH=src")
    st.stop()

run=store.metadata("run"); prov=store.metadata("provenance"); skus=store.skus()
selected=run["selected_model"]
labels={"last_value":"Last observed","seasonal_naive":"Weekly seasonal naïve","trailing_mean_28":"Trailing 28-day mean","ridge":"Global ridge","hist_gradient_boosting":"Histogram gradient boosting"}
def name(m): return labels.get(m,m)
with st.sidebar:
    st.title("DemandPulse AI")
    st.caption("FORECASTING • STOCK PLANNING")
    page=st.radio("Workspace",["Overview","SKU forecast","Model evaluation","Inventory planner","Data lineage"],label_visibility="visible")
    st.divider()
    st.caption("DATA WINDOW")
    st.write(f"{prov['start']} — {prov['end']}")
    st.caption("HISTORICAL DEMO · not live sales")
    st.write("Powered by Python, scikit-learn, SQLite, Plotly & Streamlit.")

if page=="Overview":
    header("See the demand signal","Explore observed units sold and seven-day forecasting across a fixed SKU cohort.")
    total=store.query("SELECT COUNT(*) n,SUM(units) u,SUM(gross_revenue_gbp) rev,COUNT(DISTINCT sku) skus FROM daily").iloc[0]
    score=store.metrics("holdout")
    chosen=score.loc[score.model==selected].iloc[0]
    a,b,c,d=st.columns(4)
    a.metric("Tracked products",f"{int(total.skus):,}")
    b.metric("Recorded units sold",f"{int(total.u):,}")
    c.metric("Gross recorded revenue",f"£{total.rev:,.0f}")
    d.metric("Held-out WAPE",f"{chosen.wape_pct:.1f}%")
    st.caption("Revenue is historical gross positive-sale value for this subset, not profit or current business revenue.")
    left,right=st.columns([1.65,1])
    with left:
        st.subheader("Weekly sales rhythm")
        trend=store.query("SELECT day,SUM(units) units FROM daily GROUP BY day ORDER BY day")
        trend["day"]=pd.to_datetime(trend.day)
        trend=trend.set_index("day").resample("W-MON",label="left",closed="left").units.sum().reset_index()
        chart(go.Figure(go.Scatter(x=trend.day,y=trend.units,fill="tozeroy",line=dict(color=ACCENT,width=2.5),name="Observed positive units")),360)
    with right:
        st.subheader("Sales by SKU")
        bysku=store.query("SELECT sku,SUM(units) units FROM daily GROUP BY sku ORDER BY units LIMIT 12")
        fig=go.Figure(go.Bar(x=bysku.units,y=bysku.sku.astype(str),orientation="h",marker_color=BLUE))
        fig.update_yaxes(type="category",categoryorder="array",categoryarray=bysku.sku.astype(str).tolist())
        chart(fig,360)
    st.info(f"Operational candidate: **{name(selected)}**; selected only on historical validation, before scoring holdout. "
            "Saved forecasts predict seven days after the archive's last full day.")

elif page=="SKU forecast":
    header("Seven-day forecasting","Inspect historic sales, fitted model comparisons and the final frozen future window.")
    sku=st.selectbox("Product SKU",skus)
    days=st.slider("Observed history shown (days)",28,180,84,7)
    hist=store.daily(sku); future=store.forecast(sku)
    hist=hist.tail(days)
    ftotal=future.prediction.sum()
    score=store.query("SELECT mae,wape_pct FROM sku_metrics WHERE phase='holdout' AND model=? AND sku=?",(selected,sku)).iloc[0]
    a,b,c=st.columns(3)
    a.metric("Next 7 days · predicted",f"{ftotal:,.0f} units")
    b.metric("Holdout daily MAE",f"{score.mae:,.1f} units")
    c.metric("Holdout WAPE",f"{score.wape_pct:.1f}%" if pd.notna(score.wape_pct) else "Undefined")
    st.subheader("Observed vs forecast")
    fig=go.Figure()
    fig.add_scatter(x=hist.day,y=hist.units,name="Observed units",line=dict(color=BLUE,width=2))
    fig.add_scatter(x=future.day,y=future.prediction,name="Forecast",line=dict(color=ACCENT,width=3,dash="dash"),mode="lines+markers")
    chart(fig,380)
    st.caption(f"Forecast origin {run['last_observed']}; model {name(selected)}. Future outcomes were not included in the archive.")
    tab=future.rename(columns={"prediction":"predicted_units","day":"date"}).drop(columns="model")
    tab["predicted_units"]=tab.predicted_units.round(2)
    st.dataframe(tab,hide_index=True,width="stretch")
    st.download_button("Download SKU forecast CSV",data=tab.to_csv(index=False),file_name=f"demandpulse_{sku}_forecast.csv",mime="text/csv")

elif page=="Model evaluation":
    header("Evaluate before selecting","Rolling-origin seven-day evaluation; no holdout information entered candidate selection.")
    phase_label=st.radio("Evaluation period",["Held-out test","Validation"],horizontal=True)
    phase="holdout" if phase_label=="Held-out test" else "validation"
    score=store.metrics(phase)
    score["model_name"]=score.model.map(name)
    sel=score[score.model==selected].iloc[0]
    base=score[score.model=="seasonal_naive"].iloc[0]
    weekly=store.query("SELECT wape_pct FROM weekly_metrics WHERE phase=? AND model=?",(phase,selected)).iloc[0].wape_pct
    a,b,c,d=st.columns(4)
    a.metric("Selected trailing mean" if selected=="trailing_mean_28" else "Validation-selected","28 days" if selected=="trailing_mean_28" else name(selected))
    b.metric("Selected WAPE",f"{sel.wape_pct:.1f}%")
    c.metric("Seasonal naïve daily WAPE",f"{base.wape_pct:.1f}%")
    d.metric("Selected 7-day total WAPE",f"{weekly:.1f}%")
    left,right=st.columns([1,1.25])
    with left:
        st.subheader("Pooled error by model")
        fig=px.bar(score,x="wape_pct",y="model_name",orientation="h",color="model",
                   color_discrete_map={m:(ACCENT if m==selected else "#9BB1C7") for m in score.model},
                   labels={"wape_pct":"WAPE (%)","model_name":""})
        fig.update_layout(showlegend=False)
        chart(fig,320)
    with right:
        st.subheader("Replay a product")
        sku=st.selectbox("Evaluation SKU",skus)
        kind=st.selectbox("Replay model",score.model.tolist(),index=score.model.tolist().index(selected),format_func=name)
        replay=store.backtest(sku,kind,phase)
        fig=go.Figure([
            go.Scatter(x=replay.day,y=replay.actual,name="Actual",line=dict(color=BLUE)),
            go.Scatter(x=replay.day,y=replay.prediction,name="Forecast",line=dict(color=GOLD,dash="dash"))])
        chart(fig,320)
    st.dataframe(score[["model_name","mae","rmse","wape_pct","bias_pct","n"]].rename(
        columns={"model_name":"Model","mae":"MAE","rmse":"RMSE","wape_pct":"WAPE %","bias_pct":"Bias %","n":"Predictions"}).round(2),hide_index=True,width="stretch")
    st.caption("Seven-day totals are a secondary descriptive score over the same frozen SKU/origin forecasts, not a selection metric. Lower errors are better. Bias = forecast minus actual, relative to total observed positive units. Holdout folds update history only after outcomes are observed; this is not a fixed 56-day-ahead prediction.")
    st.download_button("Download evaluation CSV",score.to_csv(index=False),"demandpulse_evaluation.csv","text/csv")

elif page=="Inventory planner":
    header("Plan replenishment","Explore a transparent, hypothetical stock policy. No real stock levels or service guarantees.")
    sku=st.selectbox("Inventory SKU",skus)
    st.caption("The following are adjustable scenario assumptions only.")
    a,b,c=st.columns(3)
    on_hand=a.number_input("On-hand units",0,1000000,100,step=10)
    inbound=b.number_input("Confirmed inbound units",0,1000000,0,step=10)
    service=c.slider("Service-level assumption",50,99,95)/100
    a,b=st.columns(2)
    lead=a.slider("Lead time (days)",1,7,3)
    review=b.selectbox("Review window (days)",list(range(0,8-lead)),index=min(3,7-lead))
    rec=inventory.recommend(sku,int(on_hand),int(inbound),lead,review,service)
    a,b,c,d=st.columns(4)
    a.metric("Inventory position",f"{rec['inventory_position']:,}")
    b.metric("Reorder point",f"{rec['reorder_point']:,}")
    c.metric("Target level",f"{rec['order_up_to_target']:,}")
    d.metric("Suggested order",f"{rec['suggested_order_units']:,} units")
    if rec["reorder_triggered"]:
        st.warning("Scenario triggers replenishment. Review supplier timing, stock and order constraints before making any decision.")
    else:
        st.success("Scenario does not trigger replenishment at this inventory position.")
    st.subheader("Explain the calculation")
    st.write(f"Lead-time demand forecast: **{rec['lead_demand']:,} units** · approximate lead-time safety stock: **{rec['safety_stock_lead']:,} units**.")
    st.write("Inventory position = on-hand + inbound. Reorder point = forecast through lead time + safety stock (rounded up). Target = forecast across lead + review window + safety stock. Order up to target only when inventory position is at or below the reorder point.")
    st.warning(rec["assumption"])
    st.download_button("Download inventory scenario CSV",pd.DataFrame([rec]).to_csv(index=False),f"demandpulse_{sku}_scenario.csv","text/csv")

else:
    header("Trace every result","Source attribution, deterministic preprocessing and the temporal evaluation contract.")
    a,b,c=st.columns(3)
    a.metric("Source rows",f"{prov['raw_rows']:,}")
    b.metric("Qualifying positive UK lines",f"{prov['qualifying_uk_product_positive_sale_lines']:,}")
    c.metric("Daily SKU observations",f"{prov['daily_rows']:,}")
    st.markdown("**Data:** Daqing Chen (2015), [Online Retail, UCI Machine Learning Repository](https://doi.org/10.24432/C5BW33), CC BY 4.0.")
    st.write("The raw archive is excluded. Customer/invoice identifiers and product descriptions are not exported. Source data are transformed into per-day SKU totals for 12 training-selected product codes.")
    st.subheader("Evaluation boundaries")
    st.dataframe(pd.DataFrame([
        {"Period":"Initial training","Start":prov["start"],"End":prov["initial_training_end"]},
        {"Period":"Validation (6 × 7 days)","Start":prov["validation_start"],"End":str((pd.Timestamp(prov["test_start"])-pd.Timedelta(days=1)).date())},
        {"Period":"Holdout (8 × 7 days)","Start":prov["test_start"],"End":prov["end"]},
        {"Period":"Archive-end prediction","Start":run["forecast_start"],"End":run["forecast_end"]}]),hide_index=True,width="stretch")
    st.subheader("Limitations")
    st.write("Observed sales are not unconstrained demand. Zero-recorded-sale dates may reflect closures, stockouts, or genuine zero sales. Returns/cancellations are excluded. The dataset is from 2010–2011; no present-day retail claims, calibrated stock policy, causal uplift, or live integration.")
    with st.expander("Source checksum and processing receipt"):
        st.json(prov)
    with st.expander("Model run receipt"):
        st.json(run)
