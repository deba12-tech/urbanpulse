from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]
@pytest.mark.skipif(not (ROOT/"data/processed/city_daily.parquet").exists(),reason="No acquired data")
def test_all_dashboard_pages():
    app=AppTest.from_file(str(ROOT/"app/main.py"),default_timeout=30).run()
    assert not app.exception
    for page in ["Air Quality Intelligence","Weather Intelligence","Traffic Intelligence","Predictive Analytics","Geospatial Explorer","City Comparison","Data Sources & Methodology"]:
        app.sidebar.radio[0].set_value(page).run(timeout=45)
        assert not app.exception, f"{page}: {app.exception}"
