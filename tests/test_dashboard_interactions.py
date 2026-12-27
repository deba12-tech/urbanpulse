"""Exercise preserved and new dashboard controls against the acquired snapshot."""
from datetime import date
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"app/main.py"
HAS_DATA=(ROOT/"data/processed/city_daily.parquet").exists()
def widget(app,kind,label):
    return next(w for w in getattr(app,kind) if w.label==label)
def assert_ok(app):
    assert not app.exception,app.exception
def navigate(app,page):
    app.sidebar.radio[0].set_value(page).run(timeout=55);assert_ok(app)
@pytest.mark.skipif(not HAS_DATA,reason="No acquired data")
def test_preserved_dashboard_controls():
    app=AppTest.from_file(str(APP),default_timeout=55).run();assert_ok(app)
    # Map station focus and shared city/date filtering.
    widget(app,"selectbox","Focus station").select_index(1).run(timeout=55);assert_ok(app)
    assert any("FOCUSED STATION" in m.value for m in app.markdown)
    app.sidebar.selectbox[0].set_value("Malda").run(timeout=55);assert_ok(app)
    app.sidebar.date_input[0].set_value((date(2026,1,1),date(2026,12,25))).run(timeout=55);assert_ok(app)
    navigate(app,"Weather Intelligence")
    assert any("No verified rainfall grid values" in m.value for m in app.markdown)
    navigate(app,"Traffic Intelligence")
    widget(app,"checkbox","Include residential and unclassified roads").set_value(True).run(timeout=55);assert_ok(app)
    navigate(app,"Geospatial Explorer")
    widget(app,"toggle","Overlay major roads").set_value(False).run(timeout=55);assert_ok(app)
    widget(app,"selectbox","Focus station").select_index(1).run(timeout=55);assert_ok(app)
    navigate(app,"Predictive Analytics")
    widget(app,"radio","Forecast window").set_value("daily").run(timeout=55);assert_ok(app)
    assert app.metric[0].value=="Prophet"
    widget(app,"selectbox","Inspect model").set_value("Persistence").run(timeout=55);assert_ok(app)
    widget(app,"selectbox","Origin").select_index(1).run(timeout=55);assert_ok(app)
    widget(app,"selectbox","Clustering algorithm").set_value("dbscan_cluster").run(timeout=55);assert_ok(app)
    # Reference readings are available separately for Siliguri, November 2025.
    app.sidebar.selectbox[0].set_value("Siliguri").run(timeout=55);assert_ok(app)
    app.sidebar.date_input[0].set_value((date(2025,11,1),date(2025,11,30))).run(timeout=55);assert_ok(app)
    navigate(app,"Air Quality Intelligence")
    widget(app,"selectbox","Indicator").set_value("pm25").run(timeout=55);assert_ok(app)
    widget(app,"radio","Resolution").set_value("Hourly").run(timeout=55);assert_ok(app)
    widget(app,"selectbox","Reference parameter").select_index(1).run(timeout=55);assert_ok(app)
    widget(app,"selectbox","Source unit").select_index(0).run(timeout=55);assert_ok(app)
    navigate(app,"City Comparison")
    widget(app,"selectbox","Compare indicator").set_value("rainfall_mm").run(timeout=55);assert_ok(app)
    navigate(app,"Data Sources & Methodology")

def test_missing_snapshot_is_explicit(monkeypatch,tmp_path):
    monkeypatch.setenv("URBANPULSE_DATA_DIR",str(tmp_path))
    app=AppTest.from_file(str(APP),default_timeout=30).run()
    assert_ok(app)
    assert any("Verified snapshot required" in m.value for m in app.markdown)
    assert not app.metric
