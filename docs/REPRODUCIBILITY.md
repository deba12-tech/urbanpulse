# Reproducibility and provenance

## Exact research snapshot versus a fresh download
126 raw source response files with matching SHA-256, original URL, retrieval timestamp and byte count comprise the verified run. Local originals are in data/raw, intentionally ignored by Git. The manifest is committed in reports/verified-run/source_manifest.json and regenerated in data/processed by prepare. Exact reproduction of published numbers requires the original archived raw bytes; an equivalent new collection from changing public services may yield different results. Keep the raw archive separately and privately. The collector validates cache sidecar hashes before reuse and reports incomplete source acquisitions as a nonzero exit after preserving successful downloads.

## Environments
- Research historical Windows lock: Python 3.10.0 and requirements-lock.txt, used for the reported measurements. Older interpreter preserved for exact reproduction; not a public-serving target.
- Supported dashboard target: Python 3.13 with app/requirements.txt.
- requirements.txt pins top-level research packages; cross-platform transitive versions may differ, so report small numerical differences rather than silently changing benchmark values.
- requirements-notebooks.txt is optional Jupyter tooling. The notebooks read the same prepared datasets, never synthetic replacements.

## Reproduction
Use the root README commands. After data preparation and forecasting, run `python -m src.data.audit` to verify every source hash, data count, actual-target join, score and chronological origin. `python -m src.models.forecast --strict` fails if any of six experiments is missing (default exploratory subset mode remains available). `python -m src.visualization.release_figures` regenerates the research figures; screenshots are separate demonstrations of the real app.

Code-only CI intentionally skips tests requiring the acquired data. The local release verification uses a fresh clone and a separately restored verified raw cache to regenerate all processing, statistical, spatial and forecasting results. The results are recorded in the release report after checking. Reacquiring every remote source is not needed for exact snapshot reproduction; remote availability and revised upstream data remain outside this guarantee.

For the original frozen source snapshot, use python -m src.data.audit --compare-reference. It checks the committed path-to-hash manifest, identical summary counts, identical validation-selected models and the original 60 metric rows. Run without this option for newly acquired or revised source snapshots.
