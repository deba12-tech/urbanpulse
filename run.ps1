$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
& ".\.venv\Scripts\python.exe" -m streamlit run app/main.py --server.port 8502 --server.address 127.0.0.1
