import pandas as pd
import numpy as np
import pytest
from demandpulse.forecast import features,predict_block,score,training_frame,backtest

def panel(n=65):
    return pd.DataFrame({"10000":np.tile([0,2,4,6,8,10,12],10)[:n],
                         "10001":np.arange(n)%5},index=pd.date_range("2020-01-01",periods=n))

def test_feature_strict_history():
    f=features(np.arange(28),pd.Timestamp("2020-01-29"),"10000",pd.Timestamp("2020-01-01"))
    assert f["lag_1"]==27 and f["lag_7"]==21 and f["lag_28"]==0
    assert f["mean_7"]==24 and f["day_index"]==28
def test_first_target_not_in_features():
    p=panel(40)
    X,y=training_frame(p)
    assert y[0]==p["10000"].iloc[28]
    assert X.iloc[0].lag_1==p["10000"].iloc[27]
def test_seasonal_recursive():
    p=panel(40)
    pred=predict_block(p,"seasonal_naive",14)
    v=pred.loc[pred.sku=="10000","prediction"].to_numpy()
    assert np.allclose(v[:7],p["10000"].iloc[-7:])
    assert np.allclose(v[:7],v[7:14])
def test_training_excludes_future():
    p=panel(63)
    from demandpulse.forecast import MODELS
    start=p.index[-7]
    changed=p.copy()
    changed.loc[start:,:]+=10000
    for m in MODELS:
        a=predict_block(p.loc[:start-pd.Timedelta(days=1)],m)
        b=predict_block(changed.loc[:start-pd.Timedelta(days=1)],m)
        np.testing.assert_allclose(a.prediction,b.prediction)
def test_score_known():
    m=score([0,10,20],[1,12,17])
    assert m["mae"]==2 and m["wape_pct"]==20 and m["n"]==3
    assert m["bias_pct"]==0
def test_zero_denominator():
    assert score([0,0],[1,0])["wape_pct"] is None
def test_model_unknown():
    with pytest.raises(ValueError):predict_block(panel(40),"not_a_model")
