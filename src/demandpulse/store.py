"""Atomic SQLite build and parameterized, read-only analytical access."""
import json
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path
import pandas as pd
from .config import DATA,ARTIFACTS,DB_PATH

def build_database(target=DB_PATH,data_dir=DATA,artifacts=ARTIFACTS):
    target=Path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_suffix(".tmp")
    temp.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(temp)) as con, con:
            daily=pd.read_csv(data_dir/"sku_daily.csv",dtype={"sku":str})
            con.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE sku(sku TEXT PRIMARY KEY);
            CREATE TABLE daily(day TEXT NOT NULL,sku TEXT NOT NULL REFERENCES sku(sku),
              units INTEGER NOT NULL CHECK(units>=0),
              gross_revenue_gbp REAL NOT NULL CHECK(gross_revenue_gbp>=0),PRIMARY KEY(day,sku));
            CREATE TABLE forecast(day TEXT NOT NULL,sku TEXT NOT NULL REFERENCES sku(sku),prediction REAL NOT NULL CHECK(prediction>=0),
              model TEXT NOT NULL,PRIMARY KEY(day,sku));
            CREATE TABLE residual(sku TEXT PRIMARY KEY REFERENCES sku(sku), residual_sd REAL NOT NULL CHECK(residual_sd>=0),residual_count INTEGER NOT NULL);
            """)
            con.executemany("INSERT INTO sku VALUES(?)",[(s,) for s in sorted(daily.sku.unique())])
            con.executemany("INSERT INTO daily VALUES(?,?,?,?)",daily[["day","sku","units","gross_revenue_gbp"]].itertuples(index=False,name=None))
            fut=pd.read_csv(artifacts/"future_forecast.csv",dtype={"sku":str})
            con.executemany("INSERT INTO forecast VALUES(?,?,?,?)",fut[["day","sku","prediction","model"]].itertuples(index=False,name=None))
            resid=pd.read_csv(artifacts/"validation_residuals.csv",dtype={"sku":str})
            con.executemany("INSERT INTO residual VALUES(?,?,?)",resid[["sku","residual_sd","residual_count"]].itertuples(index=False,name=None))
            for table,filename in [("metrics","metrics"),("sku_metrics","sku_metrics"),("fold_metrics","fold_metrics"),("weekly_metrics","weekly_metrics"),("backtest","backtest_predictions")]:
                pd.read_csv(artifacts/f"{filename}.csv",dtype={"sku":str} if table in ("sku_metrics","backtest") else None).to_sql(table,con,index=False)
            con.executescript("""CREATE INDEX daily_sku_day ON daily(sku,day);
                              CREATE INDEX forecast_sku_day ON forecast(sku,day);
                              CREATE INDEX evaluation_lookup ON backtest(phase,model,sku,day);
                              CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);""")
            for key in ("provenance","run"):
                con.execute("INSERT INTO metadata VALUES(?,?)",(key,(artifacts/f"{key}.json").read_text()))
            assert con.execute("PRAGMA foreign_key_check").fetchall()==[]
            assert con.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target

@contextmanager
def readonly(path=DB_PATH):
    path=Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError("Database missing. Run python -m demandpulse.store from the project root.")
    con=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    try:
        con.execute("PRAGMA query_only=ON")
        yield con
    finally:
        con.close()

def query(sql,params=(),path=DB_PATH):
    with readonly(path) as con:
        return pd.read_sql_query(sql,con,params=params)

def metadata(key,path=DB_PATH):
    with readonly(path) as con:
        row=con.execute("SELECT value FROM metadata WHERE key=?",(key,)).fetchone()
    if row is None: raise KeyError(key)
    return json.loads(row[0])

def skus(path=DB_PATH):
    return query("SELECT sku FROM sku ORDER BY sku",path=path).sku.tolist()

def daily(sku,path=DB_PATH):
    return query("SELECT day,units,gross_revenue_gbp FROM daily WHERE sku=? ORDER BY day",(sku,),path)
def forecast(sku,path=DB_PATH):
    return query("SELECT day,prediction,model FROM forecast WHERE sku=? ORDER BY day",(sku,),path)
def metrics(phase,path=DB_PATH):
    return query("SELECT * FROM metrics WHERE phase=? ORDER BY wape_pct",(phase,),path)
def backtest(sku,model,phase,path=DB_PATH):
    return query("SELECT day,actual,prediction,origin,fold FROM backtest WHERE sku=? AND model=? AND phase=? ORDER BY day",(sku,model,phase),path)

if __name__=="__main__":
    print("SQLite store:",build_database())
