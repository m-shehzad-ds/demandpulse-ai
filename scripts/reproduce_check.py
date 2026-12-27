"""Re-run forecasts in temporary storage and compare all numerical results."""
import json
import sys
import tempfile
from pathlib import Path
import pandas as pd,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from demandpulse.config import DATA,ARTIFACTS
from demandpulse.forecast import run

with tempfile.TemporaryDirectory() as td:
    out=Path(td)
    run(DATA,out)
    for name in ["metrics","weekly_metrics","sku_metrics","fold_metrics","future_forecast","backtest_predictions","validation_residuals"]:
        a=pd.read_csv(ARTIFACTS/f"{name}.csv")
        b=pd.read_csv(out/f"{name}.csv")
        pd.testing.assert_frame_equal(a,b,check_exact=False,rtol=1e-8,atol=1e-8)
        print(name, len(a), "rows matched")
    assert json.loads((out/"run.json").read_text()) == json.loads((ARTIFACTS/"run.json").read_text())
    print("PASS: every frozen forecast, metric and run field matches")
