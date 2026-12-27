# DemandPulse AI 1.0 · Verified release

## Environment and actual evidence

- Fresh project virtual environment: Python 3.12.16, pinned direct dependencies installed, pip dependency check passed.
- Separate Linux cloud tests: **26 pytest checks passed**, including all five Streamlit routes, inventory boundaries/controls, API responses, SQL read-only/integrity and parameterized access, chronological feature tests, metric recalculation and source aggregate integrity. One third-party Starlette TestClient deprecation warning, no failed test.
- Genuine local Linux shell launcher: Streamlit health responded `ok`; local Uvicorn /health replied status=ok and selected_model=trailing_mean_28. All other API endpoints tested with FastAPI TestClient.
- **Nine real Chromium 158/Playwright checks** at 1440×1000 desktop and 390×844 mobile: desktop five pages, mobile overview, SKU forecast CSV header+7 data rows, zero on-hand scenario input reflected in inventory position and CSV, inventory CSV record. No observed JavaScript page-error events or root-document horizontal overflow at those tested states. Full visual captures in evidence/screenshots/ (not synthetic). The mobile check covers only overview, not native mobile or all mobile page states.
- **Seven Jupyter notebook code cells** executed in a fresh Python process through IPython's in-process shell, with genuine outputs, zero errors. Standard separate-kernel TCP and IPC socket connections were blocked by the cloud sandbox; normal Jupyter client/hosted Colab and native Windows are not independently tested.
- Second ingestion from exact original UCI ZIP reproduced byte-identical aggregate checksum. Independent forecast rerun reproduced all 5,880 archived validation/holdout daily predictions, 84 future forecasts, 10 daily metric rows, 10 weekly metric rows, 120 SKU metric rows, 70 fold metric rows, 12 residual rows, and run metadata within explicit tolerance. No further model tuning was performed.
- Source raw archive is excluded; bundle contains only the CC-BY attributed aggregate and derived outputs. Releases can boot with supplied aggregate/results after dependencies are installed.

## Release scope

The source and launch scripts, local API, responsive dashboard, executed educational notebook, CI/Docker/Compose configurations and learning materials are included. No deployment to a paid or public service is claimed. GitHub Actions and Docker build/run were configured but not independently executed; native Windows launchers are supplied but not tested on Windows. No production authentication, genuine inventory, current market forecast, profit, customer behavior or claimed business improvement. No new LinkedIn publication or repository action occurred during build.

## Reproducing tests

```bash
# Run from project root using installed Python 3.12 dependencies.
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m demandpulse.store
pytest -q
python scripts/reproduce_check.py
```

For notebook: install optional requirements-notebook.txt, open notebooks/forecast_walkthrough.ipynb in a compatible local Jupyter frontend, run cells in order. In sandboxed tests the included in-process script ran all cells. For browser QA: install Playwright/Chromium separately, launch app, and run scripts/browser_qa.py with DEMANDPULSE_URL and CHROMIUM_PATH if using an external Chromium executable.

The release manifest covers all staged application files except the manifest itself. Report any discrepancy before release; do not silently substitute another dataset.
