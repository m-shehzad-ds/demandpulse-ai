# DemandPulse AI · Historical demand forecasting & inventory intelligence

A complete, reproducible local application for exploring product-level retail sales, evaluating forecast strategies, and planning **hypothetical** replenishment. Created as an AI-assisted portfolio learning project.

> **Research/demo only:** the real historical dataset is from 2010–2011; forecasts are anchored to that archive, not 2026. Recorded sales are a proxy for demand. Inventory and service inputs are scenarios, not company records.

## What is implemented

- Genuine licensed UCI Online Retail data, with 12 products selected on the initial training period (4,464 SKU-day rows).
- Five causal forecast candidates: last observation, weekly seasonal naïve, trailing 28-day mean, global ridge, histogram gradient boosting.
- Six rolling validation origins and eight held-out rolling origins, each with recursive seven-day predictions.
- SQLite relational analytics with parameterized queries and read-only connections.
- Five responsive Streamlit workspaces: overview, SKU forecast, model evaluation, inventory planner, data lineage; CSV downloads.
- Local FastAPI endpoints for health, products, forecasts, model metrics and inventory scenarios.
- Reproducibility check, automated tests, Windows/Linux launchers, CI and local container configuration.

## Architecture

```text
Licensed raw data (download separately)
         |
   ingest.py -> sanitized daily SKU aggregate + provenance/attribution
         |
  forecast.py -> validation -> frozen model choice -> held-out backtest
         |                                     |
  future forecast (archive-end) + receipts <---+
         |
   store.py -> local SQLite database, read-only queries
         |                          |
   Streamlit views              FastAPI (loopback)
         |                          |
   inventory.py: transparent hypothetical reorder calculation
```

## Verified results

Daily WAPE (weighted absolute percentage error, lower better):

| Candidate | Validation WAPE | Held-out WAPE |
|---|---:|---:|
| Last observation | 170.21% | 181.69% |
| Weekly seasonal naïve | 113.40% | 106.90% |
| Trailing 28-day mean **selected** | **96.75%** | **95.43%** |
| Global ridge | 120.36% | 96.03% |
| Histogram gradient boosting | 100.34% | 104.02% |

Validation chose the trailing mean; no retuning using holdout. Selected held-out daily MAE was **104.45 units**, RMSE **290.36 units**, bias **−6.48%**. Secondary descriptive seven-day SKU/origin-total WAPE was **60.18%** for the same frozen forecasts (seasonal naïve **65.98%**). This measures aggregations of identical predictions and is **not** a model-selection metric. There is substantial uncertainty; these errors are not accuracy percentages. A simple baseline outperformed more complex models under the specified protocol. It did not establish production readiness or stock-out reductions.

The 56-day test comprised 672 forecasts per candidate across 12 SKUs. Each fold trains on earlier observed history and predicts seven days without access to the block's actuals; later folds can use data newly observed after earlier folds. The operational seven-day forecast uses all historical observations after evaluation.

## Quick start (Python 3.12)

### Windows
1. Extract the entire ZIP to a normal local folder (not OneDrive-only or a compressed-folder preview).
2. Install free [Python 3.12](https://www.python.org/downloads/) and check the Python Launcher option.
3. Double-click `Setup_DemandPulse.bat`; internet is needed for dependency installation.
4. Double-click `Start_DemandPulse.bat`; open http://127.0.0.1:8501.
5. If that port is occupied: open Command Prompt in this folder and run `Start_DemandPulse.bat 8502`.
6. For local API documentation, run `Start_API.bat` and open http://127.0.0.1:8000/docs.
7. Close the console or press Ctrl+C to stop the application.

### Linux/macOS
```bash
bash setup.sh
bash start.sh
# Separate terminal:
PYTHONPATH=src .venv/bin/python -m uvicorn demandpulse.api:app --host 127.0.0.1 --port 8000
```

The supplied aggregate, model outputs and SQLite builder support offline **runtime** after dependency installation; no model weights or remote API key needed. The database is reconstructed locally rather than shipped as a binary.

### Container (optional)
With Docker Engine and Compose already installed:
```bash
docker compose up --build
```
Both host ports bind to loopback; no public deployment/authentication is configured. Docker/hosted CI support supplied but not independently executed in this release. The CI workflow is manual-dispatch so staging a private repository does not start paid external execution.

## Reproduce the analysis

From project root in the configured environment:
```bash
# Windows CMD: set PYTHONPATH=src
# Linux/macOS:
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m demandpulse.ingest  # downloads original CC BY raw ZIP; not committed
python -m demandpulse.forecast
python -m demandpulse.store
pytest -q
python scripts/reproduce_check.py
```
`python scripts/reproduce_check.py` uses temporary output and compares all saved evaluation/forecast rows numerically, without modifying the frozen release. Do not rerun ingest if an exact historical downloaded data archive is not desired; the small derived aggregate is included with attribution.

## Data, privacy and limitations

[Dataset attribution](DATA_ATTRIBUTION.md) · [Methodology and evaluation](docs/METHODOLOGY.md) · [Learning and interview guide](docs/LEARNING_GUIDE.md) · [Quality assurance](docs/QA.md).

Only aggregate data (SKU, day, observed positive units, gross positive-sales value) and model outputs are included. Raw checksummed UCI file is intentionally excluded. No private model weights, supplier contracts, customer/invoice identifiers, API keys, ads, real inventory or profit data.

The original SKU cohort covers 12 high-volume training-selected codes, not the entire catalogue. Weekend/holiday/no-sale data and large bulk purchases drive difficult forecast errors; there is no promotion, closure, available-stock or latent-demand evidence. Inventory planner assumes fixed lead time, no backorders and approximate independent normal residuals; service level is an input, not a verified service guarantee. Review real constraints before decisions.

## Application screenshots

Genuine browser captures from the verified local launch are in `evidence/screenshots/`.

This is an AI-assisted learning project. The owner should work through the included guide, modify parameters independently and be prepared to explain the validation protocol before using resume bullets or making skill claims.

![DemandPulse overview](evidence/screenshots/01_overview_desktop.png)

![Model evaluation](evidence/screenshots/03_model_evaluation_desktop.png)

![Inventory scenario](evidence/screenshots/04_inventory_planner_desktop.png)
