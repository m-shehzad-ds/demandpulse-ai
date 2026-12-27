"""Download public source and aggregate only the selected historical cohort."""
import argparse
import hashlib
import json
import logging
import urllib.request
import zipfile
from pathlib import Path
import pandas as pd
from .config import DATA, ARTIFACTS, SOURCE_URL, EXPECTED_SOURCE_SHA256, N_SKUS, HORIZON, VALID_FOLDS, TEST_FOLDS

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def download(dest):
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".partial")
    try:
        req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "DemandPulse-Research/1.0"})
        with urllib.request.urlopen(req, timeout=90) as response, tmp.open("wb") as out:
            while chunk := response.read(1024*1024):
                out.write(chunk)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():
                raise ValueError("Archive CRC failure")
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest

def cohort_dates(last):
    test_start = last - pd.Timedelta(days=HORIZON * TEST_FOLDS - 1)
    valid_start = test_start - pd.Timedelta(days=HORIZON * VALID_FOLDS)
    return valid_start, test_start

def aggregate(source, data_dir=DATA, artifacts=ARTIFACTS):
    source = Path(source)
    if digest(source) != EXPECTED_SOURCE_SHA256:
        raise ValueError("Source checksum differs from the pinned release; do not silently change the historical evaluation")
    logging.info("Reading only six required transaction columns")
    columns = ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "Country"]
    with zipfile.ZipFile(source) as z:
        if z.testzip():
            raise ValueError("Source archive invalid")
        names = [n for n in z.namelist() if n.lower().endswith(".xlsx")]
        if len(names) != 1:
            raise ValueError("Expected one Excel workbook")
        with z.open(names[0]) as f:
            raw = pd.read_excel(f, usecols=columns, dtype={"InvoiceNo":str, "StockCode":str})
    raw_n = len(raw)
    raw["day"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce").dt.normalize()
    start = raw["day"].min()
    final_observed = raw["day"].max()
    # Drop both partial edge dates: collection started/ended within calendar dates.
    start += pd.Timedelta(days=1)
    end = final_observed - pd.Timedelta(days=1)
    valid_start, test_start = cohort_dates(end)
    mask = (
        raw["Country"].eq("United Kingdom") &
        raw["StockCode"].str.fullmatch(r"\d{5}[A-Z]?", na=False) &
        raw["InvoiceNo"].str.fullmatch(r"\d+", na=False) &
        raw["Quantity"].gt(0) &
        raw["UnitPrice"].gt(0) &
        raw["day"].between(start, end)
    )
    df = raw.loc[mask, ["day","StockCode","Quantity","UnitPrice"]].copy()
    if df.empty:
        raise ValueError("No valid positive sales")
    # Cohort fixed by initial training sales volume, never by evaluation data.
    initial = df.loc[df["day"] < valid_start]
    ranking = initial.groupby("StockCode", as_index=False)["Quantity"].sum().sort_values(
        ["Quantity","StockCode"], ascending=[False, True])
    skus = ranking["StockCode"].head(N_SKUS).tolist()
    df = df[df["StockCode"].isin(skus)].copy()
    df["revenue_gbp"] = df["Quantity"] * df["UnitPrice"]
    agg = df.groupby(["day","StockCode"]).agg(units=("Quantity","sum"),gross_revenue_gbp=("revenue_gbp","sum"))
    # No recorded positive sales = zero, not verified zero latent demand or stockout.
    index = pd.MultiIndex.from_product([pd.date_range(start,end),sorted(skus)], names=["day","sku"])
    agg.index = agg.index.rename(["day","sku"])
    daily = agg.reindex(index, fill_value=0).reset_index()
    daily["units"] = daily["units"].astype(int)
    daily["gross_revenue_gbp"] = daily["gross_revenue_gbp"].round(2)
    data_dir.mkdir(parents=True, exist_ok=True)
    artifacts.mkdir(parents=True, exist_ok=True)
    daily.to_csv(data_dir/"sku_daily.csv", index=False, date_format="%Y-%m-%d")
    receipt = {
        "dataset": "Online Retail", "author": "Daqing Chen", "year": 2015,
        "doi": "10.24432/C5BW33", "license": "CC BY 4.0",
        "source_page": "https://archive.ics.uci.edu/dataset/352/online+retail",
        "source_url": SOURCE_URL, "source_sha256": digest(source),
        "aggregated_csv_sha256": digest(data_dir/"sku_daily.csv"),
        "raw_rows":raw_n, "qualifying_uk_product_positive_sale_lines":int(mask.sum()),
        "cohort_transaction_lines":len(df), "daily_rows":len(daily), "skus":sorted(skus),
        "start":str(start.date()), "end":str(end.date()), "source_last_date":str(final_observed.date()),
        "initial_training_end":str((valid_start-pd.Timedelta(days=1)).date()),
        "validation_start":str(valid_start.date()), "test_start":str(test_start.date()),
        "units":int(daily.units.sum()), "gross_revenue_gbp":float(daily.gross_revenue_gbp.sum().round(2)),
        "missing_sale_days_filled_zero":int((daily.units==0).sum()), 
        "notes":"Invoice/customer identifiers and descriptions are not exported. Excludes edge collection dates, cancellation/nonpositive/administrative lines; repeat lines retained. Revenue gross of returns; observed sales proxy rather than true unconstrained demand."
    }
    (artifacts/"provenance.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    logging.info("Aggregate generated: %s", json.dumps(receipt))
    return receipt

def main():
    logging.basicConfig(level=logging.INFO)
    p=argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=DATA/"online_retail.zip")
    args=p.parse_args()
    aggregate(download(args.source))
if __name__=="__main__":
    main()
