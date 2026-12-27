#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec .venv/bin/streamlit run app.py --server.port 8502 --server.address 127.0.0.1 --browser.gatherUsageStats false
