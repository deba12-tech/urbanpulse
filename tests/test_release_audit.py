from pathlib import Path
import hashlib
import pytest
from src.data.audit import verify_sources,verify_results
from src.data.prepare import OUT
def test_source_checksums_and_corruption(tmp_path):
    p=tmp_path/"sample.txt";p.write_bytes(b"test fixture only")
    m=[{"path":"sample.txt","bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}]
    assert verify_sources(m,tmp_path)==1
    p.write_bytes(b"tampered")
    with pytest.raises(RuntimeError):verify_sources(m,tmp_path)
@pytest.mark.skipif(not (OUT/"source_manifest.json").exists() or not (OUT/"model_metrics.csv").exists() or not (OUT.parent/"raw").is_dir(),reason="Acquired real data and model outputs not present in code-only checkout")
def test_real_release_integrity():
    result=verify_results()
    assert result["status"]=="passed" and result["chronological_city_horizon_runs"]==6
