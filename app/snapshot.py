"""Load an explicitly authorized private processed snapshot for the hosted dashboard.

Only the declared files are extracted, after archive identity and size checks.
Credentials are used server-side and never shown in UI or logs.
"""
from __future__ import annotations
import hashlib
import io
import os
import re
import tempfile
import zipfile
from pathlib import Path

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

FILES = (
    "backtest_predictions.parquet", "city_daily.parquet", "city_hourly.parquet",
    "forecast_metadata.json", "forecasts.parquet", "model_metrics.csv",
    "patterns.parquet", "rainfall.parquet", "reference.parquet", "road_metrics.csv",
    "seasonal_summary.csv", "source_manifest.json", "station_hourly.parquet",
    "station_quality.csv", "statistical_analysis.json", "summary.json",
    "roads/Kolkata.geojson", "roads/Malda.geojson", "roads/Siliguri.geojson",
)
MAX_ARCHIVE = 40 * 1024 * 1024
MAX_DATA = 64 * 1024 * 1024
class SnapshotError(RuntimeError):
    """Safe error with no credentials or private download locations."""

def setting(name):
    val = os.environ.get(name)
    if val:
        return val
    try:
        return st.secrets.get(name, "")
    except (FileNotFoundError, KeyError, StreamlitSecretNotFoundError):
        return ""

def configured():
    return bool(setting("URBANPULSE_SNAPSHOT_REPO") and setting("URBANPULSE_SNAPSHOT_SHA256") and setting("URBANPULSE_SNAPSHOT_TOKEN"))

def extract_archive(blob, digest, target):
    if len(blob) > MAX_ARCHIVE or hashlib.sha256(blob).hexdigest() != digest.lower():
        raise SnapshotError("Snapshot integrity verification failed.")
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            members = archive.infolist()
            if len(members) != len(FILES) or set(x.filename for x in members) != set(FILES):
                raise SnapshotError("Unexpected snapshot contents.")
            if sum(x.file_size for x in members) > MAX_DATA:
                raise SnapshotError("Snapshot exceeds the prepared-data size limit.")
            target = Path(target)
            for name in FILES:
                data = archive.read(name)
                dest = target / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
    except (OSError, zipfile.BadZipFile, RuntimeError) as e:
        if isinstance(e, SnapshotError):
            raise
        raise SnapshotError("Snapshot could not be unpacked.") from None

def fetch_archive(repo, ref, token):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", ref):
        raise SnapshotError("Invalid snapshot repository configuration.")
    url = f"https://api.github.com/repos/{repo}/contents/snapshot.zip"
    try:
        with requests.get(url, params={"ref": ref}, headers={
            "Accept":"application/vnd.github.raw+json",
            "Authorization":f"Bearer {token}",
            "X-GitHub-Api-Version":"2022-11-28",
        }, stream=True, timeout=(10,60)) as response:
            if response.status_code != 200:
                raise SnapshotError("Private snapshot download was not authorized or available.")
            chunks=[]
            size=0
            for chunk in response.iter_content(chunk_size=1024*1024):
                size+=len(chunk)
                if size>MAX_ARCHIVE:
                    raise SnapshotError("Snapshot exceeds the archive size limit.")
                chunks.append(chunk)
            return b"".join(chunks)
    except requests.RequestException:
        raise SnapshotError("Private snapshot connection failed.") from None

@st.cache_resource(show_spinner=False)
def cached_snapshot(repo, ref, digest, token):
    if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise SnapshotError("Invalid snapshot integrity configuration.")
    blob = fetch_archive(repo, ref, token)
    directory = tempfile.TemporaryDirectory(prefix="urbanpulse-snapshot-")
    try:
        extract_archive(blob,digest,directory.name)
    except Exception:
        directory.cleanup()
        raise
    return directory

def hosted_path():
    return Path(cached_snapshot(
        setting("URBANPULSE_SNAPSHOT_REPO"),
        setting("URBANPULSE_SNAPSHOT_REF") or "main",
        setting("URBANPULSE_SNAPSHOT_SHA256"),
        setting("URBANPULSE_SNAPSHOT_TOKEN"),
    ).name)
