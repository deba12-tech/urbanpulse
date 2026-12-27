import numpy as np
import pandas as pd
from src.data.prepare import clean_wbpcb,aggregates,parse_direction
def test_validity_and_no_fabrication():
    station={"city":"Siliguri","id":1,"location":"Test fixture","lat":26.7,"long":88.4}
    raw=[{"date":"2024-01-01","hour":1,"AQI":50,"pm25_avg":"12.5","ext_humi_avg":"110","wind_direction_avg":"(due) N"},{"date":"2024-01-01","hour":25,"AQI":33,"pm25_avg":"11"}]
    d,q=clean_wbpcb(raw,station,"synthetic unit test only")
    assert len(d)==1 and q["invalid_timestamp"]==1
    assert np.isnan(d.humidity.iloc[0]) and d.aqi.iloc[0]==50
    assert d.wind_direction.iloc[0]==0 and np.isnan(d.pm10.iloc[0])
def test_18_hour_threshold():
    time=pd.date_range("2024-01-01",periods=24,freq="h")
    d=pd.DataFrame({"city":"Malda","timestamp":time,"station_id":1,"aqi":[50.]*17+[np.nan]*7,"wind_direction":0})
    for c in ("pm25","pm10","no2_source","so2_source","temperature","humidity","wind_speed"):d[c]=np.nan
    h,days=aggregates(d)
    assert np.isnan(days.aqi.iloc[0]) and days.aqi_hours.iloc[0]==17
    assert h.stations_reporting.sum()==17
def test_direction():
    assert parse_direction("(due) W")==270
    assert np.isnan(parse_direction("unknown"))

def test_wind_direction_only_with_observed_positive_speed():
    t=pd.Timestamp("2025-01-01")
    x=pd.DataFrame({"city":["Malda","Malda"],"timestamp":[t,t],"station_id":[1,2],"aqi":[50,60],"wind_direction":[90,0],"wind_speed":[2,np.nan]})
    for c in ("pm25","pm10","no2_source","so2_source","temperature","humidity"):x[c]=np.nan
    h,_=aggregates(x)
    assert np.isclose(h.wind_direction.iloc[0],90)
