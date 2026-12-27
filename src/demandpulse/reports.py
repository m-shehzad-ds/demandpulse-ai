"""HTML export of actual model evidence and hypothetical planning scenarios."""
import html
import pandas as pd
from . import v2store,store
from .config import DB_PATH

STYLE="""<style>body{font-family:Arial,sans-serif;max-width:1000px;margin:45px auto;padding:18px;color:#17283D}
h1{color:#123250}h2{color:#0b7476}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:8px;border:1px solid #dbe5ed;text-align:left}th{background:#e5f1f3}p{line-height:1.5}.note{background:#fff4db;padding:12px;border-radius:8px}</style>"""
def render_report(phase="holdout",sku=None,scenario=None,path=DB_PATH):
    if phase not in ("selection","holdout"):raise ValueError("Unknown phase")
    run=store.metadata("run_v2",path)
    m=v2store.metrics(phase,path)
    c=v2store.rows("coverage","WHERE level='overall'",path=path)
    body=["<!doctype html><html lang='en'><meta charset='utf-8'>",STYLE,
          "<h1>DemandPulse AI 2.0 — Analytical report</h1>",
          f"<p>Frozen retrospective analysis; V1 remains the conservative incumbent • phase: {html.escape(phase)} • selected: {html.escape(run['selected_method'])}</p>",
          f"<p class='note'>{html.escape(run['qualification'])}</p>",
          "<h2>Daily model comparison</h2>",m[["method","mae","rmse","wape_pct","bias_pct","n"]].round(3).to_html(index=False),
          "<h2>Marginal uncertainty coverage, historical holdout</h2>",c.to_html(index=False),
          f"<p>{html.escape(run['interval_qualification'])}</p>"]
    if sku:
        f=v2store.forecast(sku,path)
        if f.empty:raise ValueError("Unknown SKU")
        body += [f"<h2>Archive-end forecast for {html.escape(sku)}</h2>",f[["day","prediction","lower","upper","v1_prediction"]].round(2).to_html(index=False)]
    if scenario:
        body += ["<h2>Hypothetical inventory comparison</h2>",pd.DataFrame([{"candidate":"V1 incumbent",**scenario["incumbent_v1"]},{"candidate":"V2 research point",**scenario["point"]},{"candidate":"V2 research stress",**scenario["stress"]}]).to_html(index=False),
                 "<p class='note'>These are hypothetical stock, cost and lead assumptions. No order is placed.</p>"]
    body+=["<p>Data: Daqing Chen (2015), UCI Online Retail, DOI: 10.24432/C5BW33, CC BY 4.0. Transformed historical positive-sale units; not current data or true latent demand.</p></html>"]
    return "\n".join(body)
