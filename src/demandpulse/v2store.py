"""Version 2 store: preserve all V1 tables; add validated V2 result tables."""
import sqlite3,json
from pathlib import Path
from contextlib import closing
import pandas as pd
from . import store
from .config import DATA,ARTIFACTS,DB_PATH

TABLES=["tuning_metrics","comparison_predictions","comparison_metrics","weekly_metrics","sku_metrics","calibration_predictions","interval_calibration","holdout_intervals","coverage","future","explanations","sku_diagnostics","weekday_profile","v1_weekday_errors"]

def build_database(target=DB_PATH,data_dir=DATA,artifacts=ARTIFACTS):
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_suffix(".v2")
    temp.unlink(missing_ok=True)
    try:
        store.build_database(temp,data_dir,artifacts)
        with closing(sqlite3.connect(temp)) as con, con:
            for table in TABLES:
                df=pd.read_csv(artifacts/"v2"/f"{table}.csv",dtype={"sku":str} if table in ("comparison_predictions","sku_metrics","calibration_predictions","holdout_intervals","future","explanations","sku_diagnostics") else None)
                df.to_sql("v2_"+table,con,index=False)
            con.executescript("""
                CREATE UNIQUE INDEX v2_future_key ON v2_future(day,sku);
                CREATE UNIQUE INDEX v2_holdout_key ON v2_holdout_intervals(day,sku);
                CREATE INDEX v2_comp_lookup ON v2_comparison_predictions(phase,method,sku,day);
                CREATE UNIQUE INDEX v2_diag_sku ON v2_sku_diagnostics(sku);
            """)
            con.execute("INSERT INTO metadata VALUES(?,?)",("run_v2",(artifacts/"v2"/"run.json").read_text()))
            assert con.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
        temp.replace(target)
    finally:temp.unlink(missing_ok=True)
    return target

def rows(table,where="",params=(),path=DB_PATH):
    if table not in TABLES:raise ValueError("Unknown V2 table")
    # where fragments are internal fixed literals; values always bound separately.
    return store.query(f"SELECT * FROM v2_{table} {where}",params,path)

def forecast(sku,path=DB_PATH):
    return rows("future","WHERE sku=? ORDER BY day",(sku,),path)
def metrics(phase,path=DB_PATH):
    return rows("comparison_metrics","WHERE phase=? ORDER BY wape_pct",(phase,),path)
def replay(phase,method,sku,path=DB_PATH):
    return rows("comparison_predictions","WHERE phase=? AND method=? AND sku=? ORDER BY day",(phase,method,sku),path)
def intervals(sku,path=DB_PATH):
    return rows("holdout_intervals","WHERE sku=? ORDER BY day",(sku,),path)
def explanation(sku,path=DB_PATH):
    return rows("explanations","WHERE sku=?",(sku,),path)

if __name__=="__main__":
    print("DemandPulse V2 SQLite store:",build_database())
