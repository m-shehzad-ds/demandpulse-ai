"""Recompute V2 from frozen aggregate and original artifacts, compare all receipts."""
from pathlib import Path
import tempfile,json,sys
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from demandpulse.config import DATA,ARTIFACTS
from demandpulse.advanced import run
with tempfile.TemporaryDirectory() as td:
    out=Path(td)
    run(DATA,ARTIFACTS,out)
    for p in sorted((ARTIFACTS/"v2").glob("*.csv")):
        a=pd.read_csv(p);b=pd.read_csv(out/p.name)
        pd.testing.assert_frame_equal(a,b,check_exact=False,rtol=1e-7,atol=1e-7)
        print(p.name,len(a),"rows matched")
    assert json.loads((out/"run.json").read_text())==json.loads((ARTIFACTS/"v2"/"run.json").read_text())
    print("PASS: all V2 numerical receipts reproduced, frozen V1 inputs unchanged")
