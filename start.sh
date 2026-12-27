#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=src
test -x .venv/bin/python || { echo "Run ./setup.sh first."; exit 1; }
test -f runtime/demandpulse.sqlite || .venv/bin/python -m demandpulse.v2store
exec .venv/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port "${1:-8501}"
