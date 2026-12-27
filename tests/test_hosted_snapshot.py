from pathlib import Path
import hashlib
import io
import zipfile
import pytest
from app.snapshot import FILES, extract_archive, SnapshotError
ROOT=Path(__file__).resolve().parents[1]
def test_rejects_unverified_archive(tmp_path):
    with pytest.raises(SnapshotError,match="integrity"):
        extract_archive(b"wrong", "0"*64, tmp_path)
def test_rejects_unexpected_archive_member(tmp_path):
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w") as z:
        z.writestr("../unexpected","reject")
    blob=bio.getvalue()
    with pytest.raises(SnapshotError,match="Unexpected"):
        extract_archive(blob,hashlib.sha256(blob).hexdigest(),tmp_path)
    assert not list(tmp_path.iterdir())
@pytest.mark.skipif(not (ROOT/"data/processed/station_hourly.parquet").exists(),reason="No acquired data")
def test_extracts_exact_verified_snapshot(tmp_path):
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w",zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(ROOT/"data/processed"/name,arcname=name)
    blob=bio.getvalue()
    extract_archive(blob,hashlib.sha256(blob).hexdigest(),tmp_path)
    assert all((tmp_path/name).read_bytes()==(ROOT/"data/processed"/name).read_bytes() for name in FILES)

@pytest.mark.skipif(not (ROOT/"data/processed/station_hourly.parquet").exists(),reason="No acquired data")
def test_hosted_mode_routes_to_full_dashboard(monkeypatch,tmp_path):
    from src.data import prepare
    from app import snapshot
    from streamlit.testing.v1 import AppTest
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w",zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(ROOT/"data/processed"/name,arcname=name)
    blob=bio.getvalue()
    monkeypatch.setattr(prepare,"OUT",tmp_path)
    monkeypatch.delenv("URBANPULSE_DATA_DIR",raising=False)
    monkeypatch.delenv("URBANPULSE_PUBLIC_RESULTS",raising=False)
    monkeypatch.setenv("URBANPULSE_SNAPSHOT_REPO","example/test")
    monkeypatch.setenv("URBANPULSE_SNAPSHOT_SHA256",hashlib.sha256(blob).hexdigest())
    monkeypatch.setenv("URBANPULSE_SNAPSHOT_TOKEN","test-transport-only")
    monkeypatch.setattr(snapshot,"fetch_archive",lambda *_:blob)
    app=AppTest.from_file(str(ROOT/"app/main.py"),default_timeout=45).run()
    assert not app.exception
    assert app.sidebar.date_input[0].label=="Historical period"
    assert any(w.label=="Focus station" for w in app.selectbox)
    assert not any("Published results edition" in m.value for m in app.markdown)
    app.sidebar.radio[0].set_value("Predictive Analytics").run(timeout=45)
    assert not app.exception
    assert app.metric[0].value=="XGBoost"
