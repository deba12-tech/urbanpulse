"""Public research view works from committed aggregate evidence only."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
APP=Path(__file__).resolve().parents[1]/"app/main.py"
def test_public_results_all_sections(monkeypatch):
    monkeypatch.setenv("URBANPULSE_PUBLIC_RESULTS","1")
    app=AppTest.from_file(str(APP),default_timeout=45).run()
    assert not app.exception
    assert app.metric[0].value=="278,419"
    assert any("Published results edition" in m.value for m in app.markdown)
    for page in ["Air Quality Intelligence","Weather Intelligence","Traffic Intelligence","Predictive Analytics","Geospatial Explorer","City Comparison","Data Sources & Methodology"]:
        app.sidebar.radio[0].set_value(page).run(timeout=45)
        assert not app.exception, page
    app.sidebar.selectbox[0].set_value("Malda").run(timeout=45)
    app.sidebar.radio[0].set_value("Predictive Analytics").run(timeout=45)
    next(r for r in app.radio if r.label=="Forecast window").set_value("daily").run(timeout=45)
    assert not app.exception
    assert app.metric[0].value=="Prophet"

def test_code_only_automatically_shows_public_results(monkeypatch,tmp_path):
    from src.data import prepare
    monkeypatch.delenv("URBANPULSE_DATA_DIR",raising=False)
    monkeypatch.delenv("URBANPULSE_PUBLIC_RESULTS",raising=False)
    monkeypatch.setattr(prepare,"OUT",tmp_path)
    app=AppTest.from_file(str(APP),default_timeout=45).run()
    assert not app.exception
    assert app.metric[0].value=="278,419"
    assert any("Published results edition" in m.value for m in app.markdown)
