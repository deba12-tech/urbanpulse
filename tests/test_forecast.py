import numpy as np,pandas as pd
from src.models.forecast import CONFIG,training_frame,origin_positions,predict_batch
def test_training_features_only_see_past():
    y=pd.Series(np.arange(100,dtype=float),index=pd.date_range("2024-01-01",periods=100,freq="D"))
    conf=CONFIG["daily"]
    x=training_frame(y,conf)
    changed=y.copy();changed.iloc[50:]=9999
    x2=training_frame(changed,conf)
    np.testing.assert_allclose(x[:51],x2[:51],equal_nan=True)
    assert x[50,0]==49
def test_validation_origins_within_period():
    y=pd.Series(1.,index=pd.date_range("2024-01-01",periods=100,freq="D"))
    o=origin_positions(y,70,85,7)
    assert all(x>=69 and x+7<85 for x in o)
def test_naive_forecast_never_peeks():
    y=pd.Series(np.arange(100,dtype=float),index=pd.date_range("2024-01-01",periods=100,freq="D"))
    p=predict_batch("Persistence",None,y,[60],CONFIG["daily"])
    assert p.shape==(1,7) and np.all(p==60)
